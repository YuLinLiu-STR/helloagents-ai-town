"""对话服务：限流、去重、记忆检索、真实大模型 / Mock 降级、规则校验与关系更新。"""
from __future__ import annotations

import json
import logging
import random
import re
import time
from datetime import datetime, timedelta, timezone

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError

from app.agents.perception import emotion_label, perceive, world_context_text
from app.config import get_settings
from app.database import repositories as repo
from app.database.connection import get_session_factory
from app.database.models import Message
from app.memory import retrieval
from app.memory.memory_manager import memory_manager
from app.memory.retrieval import parse_tags
from app.services.llm_service import get_llm_service
from app.services.mock_llm import detect_intents, mock_llm
from app.services.rate_limit import rate_limiter
from app.simulation.relationship_system import apply_signal, level_of, VALID_SIGNALS
from app.simulation.time_system import fmt_hm

logger = logging.getLogger(__name__)

VALID_EMOTIONS = {
    "neutral", "happy", "sad", "angry", "tired", "excited", "calm", "curious", "focused",
    "confident", "relaxed", "sleepy", "stressed", "hungry", "confused", "shy", "grateful", "worried", "aloof",
}
ACTION_WHITELIST = {
    "idle", "walk", "work", "sit", "eat", "drink_coffee", "rest", "talk", "read", "use_computer",
    "play_music", "observe", "sleep", "free_time", "charge", "meeting", "attend_meeting",
}

INITIATIVE_TEMPLATES = {
    "zero": "刚才聊的事我想了一下。……谢谢。下次有事可以来找我。",
    "rain": "今天和你聊天很开心呀，晚安～明天也要好好照顾自己。",
    "chen": "刚才的交流很有价值。有想法随时找我，我们推进一下。",
    "summer": "今天谢谢你陪我说了这么多！下次来店里，我请你喝一杯新品～",
    "m07": "互动记录已保存。感谢您今天的耐心，我学到了新的东西。",
    "echo": "今天聊得不错。下次演出给你留个好位置，记得来。",
    "pixel": "喵。",
}

RELATIONSHIP_DEFAULTS = {"affection": 32, "trust": 22, "respect": 38, "familiarity": 18, "conflict": 2}


class DialogueError(Exception):
    def __init__(self, code: str, message: str, status: int = 400, extra: dict | None = None):
        super().__init__(message)
        self.code = code
        self.message = message
        self.status = status
        self.extra = extra or {}


def extract_json(text: str) -> dict | None:
    if not text:
        return None
    t = text.strip()
    if t.startswith("```"):
        t = re.sub(r"^```[a-zA-Z]*\s*", "", t)
        t = re.sub(r"\s*```$", "", t)
    try:
        data = json.loads(t)
        return data if isinstance(data, dict) else None
    except Exception:
        pass
    m = re.search(r"\{[\s\S]*\}", t)
    if not m:
        return None
    try:
        data = json.loads(m.group(0))
        return data if isinstance(data, dict) else None
    except Exception:
        return None


def validate_dialogue_output(raw_text: str, character: dict) -> dict | None:
    """校验模型输出的结构与字段，任何越界内容都会被裁剪或拒绝。"""
    data = extract_json(raw_text)
    if not data:
        return None
    reply = data.get("reply")
    if not isinstance(reply, str) or not reply.strip():
        return None
    reply = re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f]", "", reply).strip().replace("\n", " ")
    max_chars = max(60, int(character.get("speech", {}).get("max_characters", 100)))
    if len(reply) > max_chars * 2:
        reply = reply[: max_chars * 2].rstrip() + "…"
    emotion = data.get("emotion") if isinstance(data.get("emotion"), str) else "neutral"
    if emotion not in VALID_EMOTIONS:
        emotion = "neutral"
    signal = data.get("relationship_signal") if isinstance(data.get("relationship_signal"), str) else "neutral"
    if signal not in VALID_SIGNALS:
        signal = "neutral"
    suggested = data.get("suggested_action")
    if not isinstance(suggested, str) or suggested not in ACTION_WHITELIST:
        suggested = None
    cand = data.get("memory_candidate")
    memory_candidate = None
    if isinstance(cand, dict):
        content = cand.get("content")
        if isinstance(content, str) and 2 <= len(content.strip()) <= 120:
            try:
                importance = int(cand.get("importance", 5))
            except Exception:
                importance = 5
            memory_candidate = {"content": content.strip(), "importance": max(1, min(10, importance))}
    return {
        "reply": reply, "emotion": emotion, "memory_candidate": memory_candidate,
        "relationship_signal": signal, "suggested_action": suggested,
    }


class DialogueService:
    def __init__(self):
        self.rng = random.Random()

    @property
    def settings(self):
        return get_settings()

    # ------------------------------------------------------------------
    def _check_rate_limits(self, session_id: str, client_ip: str) -> None:
        s = self.settings
        checks = [
            (f"sess:min:{session_id}", s.session_chat_per_minute, 60.0, "每分钟"),
            (f"sess:hour:{session_id}", s.session_chat_per_hour, 3600.0, "每小时"),
            (f"ip:min:{client_ip}", s.ip_chat_per_minute, 60.0, "每分钟"),
        ]
        for key, limit, window, label in checks:
            allowed, retry = rate_limiter.check(key, limit, window)
            if not allowed:
                raise DialogueError("RATE_LIMITED", f"消息发送太频繁了，请 {retry} 秒后再试（{label}上限 {limit} 条）", 429,
                                   {"retry_after": retry})
        for key, _limit, window, _label in checks:
            rate_limiter.add(key, window)

    # ------------------------------------------------------------------
    async def _select_memories(self, db, session_id: str, npc_id: str, message: str, intents: dict) -> list:
        mems = await repo.list_memories(db, scope="private", session_id=session_id, npc_id=npc_id, limit=100)
        if intents.get("ask_memory"):
            if any(k in message for k in ("名字", "叫什么", "我是谁")):
                kw_tags, kw_text = {"name"}, ("名字",)
            elif any(k in message for k in ("喜欢", "爱好", "口味")):
                kw_tags, kw_text = {"preference", "like"}, ("喜欢",)
            elif any(k in message for k in ("不喜欢", "讨厌")):
                kw_tags, kw_text = {"preference", "dislike"}, ("不喜欢", "讨厌")
            else:
                kw_tags, kw_text = set(), ()
            filtered = [m for m in mems if (kw_tags & set(parse_tags(m.tags))) or any(k in m.content for k in kw_text)]
            if filtered:
                filtered.sort(key=lambda m: (m.importance, m.created_at), reverse=True)
                return filtered[:5]
            return []
        return [m for m, _ in retrieval.retrieve(mems, message, top_k=5)]

    # ------------------------------------------------------------------
    def _build_prompt(self, character: dict, perception: dict, relationship, memories: list,
                      recent: list, message: str) -> list[dict]:
        s = self.settings
        tpl_path = s.prompts_dir / "dialogue.txt"
        template = tpl_path.read_text(encoding="utf-8") if tpl_path.exists() else (
            "你是{character_profile}。{personality}{speech_style}{world_context}{current_state}{relationship}"
            "{relevant_memories}{recent_messages}请用简体中文简短回答，并输出 JSON。")
        profile = (f"{character['name']}（{character.get('english_name', '')}），{character.get('age', '')}岁，"
                   f"{character.get('occupation', '')}。性格特质：{'、'.join(character.get('traits', []))}。"
                   f"喜欢：{'、'.join(character.get('likes', []))}；不喜欢：{'、'.join(character.get('dislikes', []))}。"
                   f"目标：{'；'.join(character.get('goals', []))}。")
        personality = json.dumps(character.get("personality", {}), ensure_ascii=False)
        speech_style = character.get("speech", {}).get("style", "")
        rel_text = (f"好感 {relationship.affection}，信任 {relationship.trust}，熟悉 {relationship.familiarity}，"
                    f"关系等级：{level_of(relationship.affection)[1]}。") if relationship else "初次见面。"
        mem_text = "\n".join(f"- {m.content}" for m in memories) if memories else "（暂无相关记忆）"
        recent_text = "\n".join(f"{'玩家' if c['role'] == 'user' else character['name']}：{c['content']}" for c in recent[-6:]) or "（无）"
        system_prompt = template.format(
            character_profile=profile, personality=personality, speech_style=speech_style,
            world_context=world_context_text(perception), current_state=(
                f"精力 {int(perception['energy'])}，饥饿 {int(perception['hunger'])}，压力 {int(perception['stress'])}，"
                f"情绪 {emotion_label(perception['emotion'])}，正在{perception['action_label']}。"),
            relationship=rel_text, relevant_memories=mem_text, recent_messages=recent_text,
        )
        system_prompt += (
            "\n\n请只输出一个 JSON 对象，不要输出其他文字，格式："
            '{"reply":"回复内容","emotion":"neutral|happy|sad|tired|excited|calm|curious|focused|confident|relaxed|grateful|shy|worried",'
            '"memory_candidate":{"content":"值得长期记住的、关于玩家的事实（没有则为 null）","importance":1到10},'
            '"relationship_signal":"neutral|friendly|sharing|gift|deep|cold|conflict","suggested_action":null}。'
            "memory_candidate 只在玩家明确告诉你关于他自己的事实（名字、喜好、厌恶、赠礼、重要经历）时才给出。")
        messages = [{"role": "system", "content": system_prompt}]
        for c in recent[-6:]:
            if c["role"] == "user":
                messages.append({"role": "user", "content": c["content"]})
            else:
                # 历史回复按 JSON 结构回填：给模型稳定的输出格式示范。
                # 实测（DeepSeek）若历史 assistant 消息是纯文本，多轮对话时模型会模仿纯文本而不再输出 JSON，
                # 导致校验失败并降级为演示回复。
                messages.append({"role": "assistant", "content": json.dumps({"reply": c["content"]}, ensure_ascii=False)})
        messages.append({"role": "user", "content": message})
        return messages

    # ------------------------------------------------------------------
    async def send(self, *, session_id: str, request_id: str, npc_id: str, message: str, client_ip: str = "unknown") -> dict:
        settings = self.settings
        from app.simulation.world_engine import get_world_engine
        engine = get_world_engine()
        await engine.initialize()
        if npc_id not in engine.characters:
            raise DialogueError("NPC_NOT_FOUND", "未找到指定角色", 404)
        message = message.strip()
        if not message:
            raise DialogueError("EMPTY_MESSAGE", "消息不能为空", 400)
        if len(message) > settings.max_message_length:
            raise DialogueError("MESSAGE_TOO_LONG", f"消息过长，最多 {settings.max_message_length} 个字符", 400)

        factory = get_session_factory()
        # ---------- 阶段 1：去重、限流、读取上下文（短事务） ----------
        async with factory() as db:
            existing = await repo.get_processed_request(db, session_id, request_id)
            if existing is not None:
                try:
                    return json.loads(existing.response_json)
                except Exception:
                    pass
        self._check_rate_limits(session_id, client_ip)

        character = engine.characters[npc_id]
        async with factory() as db:
            recent = await repo.recent_conversations(db, session_id, npc_id, limit=10)
            recent_dicts = [{"role": c.role, "content": c.content} for c in recent]
            intents = detect_intents(message)
            memories = await self._select_memories(db, session_id, npc_id, message, intents)
            memory_dicts = [{"content": m.content, "importance": m.importance, "tags": parse_tags(m.tags)} for m in memories]
            rel = await repo.ensure_relationship(db, session_id, npc_id, "player", defaults=RELATIONSHIP_DEFAULTS)
            before = {"affection": rel.affection, "trust": rel.trust, "respect": rel.respect,
                      "familiarity": rel.familiarity, "conflict": rel.conflict}
            await db.commit()

        perception = perceive(engine, npc_id)
        world = engine.world

        # ---------- 阶段 2：生成回复（不持有数据库事务） ----------
        result: dict | None = None
        source = "demo"
        degraded = False
        llm = get_llm_service()
        if llm.enabled:
            messages = self._build_prompt(character, perception, rel, memories, recent_dicts, message)
            t0 = time.perf_counter()
            llm_res = await llm.generate(messages, call_type="dialogue", session_id=session_id,
                                         max_tokens=settings.llm_max_tokens)
            if llm_res is not None:
                parsed = validate_dialogue_output(llm_res.content, character)
                if parsed is not None:
                    result = parsed
                    source = "llm"
                else:
                    degraded = True
                    logger.warning("LLM 输出格式异常，降级为演示回复 (%.0fms)", (time.perf_counter() - t0) * 1000)
            else:
                degraded = True
        if result is None:
            if source != "llm":
                degraded = degraded or llm.enabled
            result = mock_llm.generate_dialogue(
                character, message, memory_dicts,
                context={"state": {"stress": perception["stress"], "energy": perception["energy"]},
                         "perception": perception, "rng": self.rng},
            )
            source = "demo"

        # ---------- 阶段 3：规则结算并持久化（短事务） ----------
        async with factory() as db:
            # 再次检查去重（并发相同 request_id）
            existing = await repo.get_processed_request(db, session_id, request_id)
            if existing is not None:
                try:
                    return json.loads(existing.response_json)
                except Exception:
                    pass

            rel, _changes, _capped = await apply_signal(
                db, session_id=session_id, source_id=npc_id, target_id="player",
                signal=result.get("relationship_signal", "neutral"), game_day=world.day, rng=self.rng,
            )
            changes = {
                "affection": rel.affection - before["affection"], "trust": rel.trust - before["trust"],
                "respect": rel.respect - before["respect"], "familiarity": rel.familiarity - before["familiarity"],
                "conflict": rel.conflict - before["conflict"],
            }
            # 保存记忆候选（仅规则确认后）
            memory_saved = False
            candidates = result.get("memory_candidates") or ([result["memory_candidate"]] if result.get("memory_candidate") else [])
            saved_contents: list[str] = []
            for cand in candidates:
                if not cand or not cand.get("content"):
                    continue
                content = str(cand["content"]).strip()[:120]
                if len(content) < 2:
                    continue
                cand_intents = detect_intents(message)
                tags = ["dialogue"]
                mtype = "semantic"
                if any(k in content for k in ("名字",)):
                    tags.append("name")
                if any(k in content for k in ("喜欢", "不喜欢", "讨厌")):
                    tags.append("preference")
                if "请" in content or "送" in content:
                    tags.extend(["gift", "episodic"])
                    mtype = "episodic"
                elif "名字" in content:
                    mtype = "semantic"
                _mem, created = await memory_manager.add_private(
                    db, session_id=session_id, npc_id=npc_id, content=content,
                    importance=int(cand.get("importance", 5)), memory_type=mtype,
                    emotion=result.get("emotion", "neutral"), tags=tags, game_day=world.day,
                )
                memory_saved = memory_saved or created
                saved_contents.append(content)

            await repo.add_conversation(db, session_id=session_id, npc_id=npc_id, role="user", content=message,
                                        emotion="neutral", source="player", request_id=request_id,
                                        game_day=world.day, game_minute=world.minute)
            await repo.add_conversation(db, session_id=session_id, npc_id=npc_id, role="assistant",
                                        content=result["reply"], emotion=result.get("emotion", "neutral"),
                                        source=source, request_id=request_id, game_day=world.day, game_minute=world.minute)
            world.dialogues_today += 1
            await repo.complete_task(db, session_id, "greet_resident")
            if npc_id == "summer":
                await repo.complete_task(db, session_id, "visit_cafe")

            # 主动消息（满足条件时）
            await self._maybe_initiative_message(db, session_id, npc_id, character, rel, changes, memory_saved, world)

            response = {
                "npc_id": npc_id, "reply": result["reply"], "emotion": result.get("emotion", "neutral"),
                "relationship": {"affection": rel.affection, "trust": rel.trust, "respect": rel.respect,
                                 "familiarity": rel.familiarity, "conflict": rel.conflict,
                                 "level": level_of(rel.affection)[1]},
                "changes": changes, "source": source, "memory_saved": memory_saved, "degraded": degraded,
            }
            await repo.save_processed_request(db, session_id, request_id, response)
            try:
                await db.commit()
            except IntegrityError:
                await db.rollback()
                existing = await repo.get_processed_request(db, session_id, request_id)
                if existing is not None:
                    return json.loads(existing.response_json)
                raise
        engine.touch_activity()
        logger.info("dialogue npc=%s source=%s memory_saved=%s degraded=%s", npc_id, source, memory_saved, degraded)
        return response

    async def _maybe_initiative_message(self, db, session_id: str, npc_id: str, character: dict, rel, changes: dict,
                                        memory_saved: bool, world) -> None:
        """NPC 主动消息：有过交流、关系达标、不在冷却时间、有真实互动。"""
        if rel.affection < 20:
            return
        if not (memory_saved or changes.get("affection", 0) >= 2):
            return
        cutoff = datetime.now(timezone.utc) - timedelta(hours=4)
        res = await db.execute(
            select(Message).where(Message.session_id == session_id, Message.npc_id == npc_id,
                                  Message.kind == "initiative", Message.created_at >= cutoff).limit(1)
        )
        if res.scalar_one_or_none() is not None:
            return
        text = INITIATIVE_TEMPLATES.get(npc_id, "刚才和你聊天很开心。下次再聊。")
        await repo.add_message(db, session_id=session_id, npc_id=npc_id, content=text, kind="initiative",
                               game_day=world.day, game_minute=world.minute)

    async def history(self, session_id: str, npc_id: str, limit: int = 60) -> list[dict]:
        factory = get_session_factory()
        async with factory() as db:
            rows = await repo.recent_conversations(db, session_id, npc_id, limit=limit)
        return [{"role": r.role, "content": r.content, "emotion": r.emotion, "source": r.source,
                 "created_at": r.created_at.isoformat() if r.created_at else None,
                 "game_time": f"第{r.game_day}天 {fmt_hm(r.game_minute)}"} for r in rows]


dialogue_service = DialogueService()
