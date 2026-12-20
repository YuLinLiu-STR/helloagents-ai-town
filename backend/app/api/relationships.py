"""社会关系与玩家交互接口。"""
from __future__ import annotations

import random

from fastapi import APIRouter, Depends, Request
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import repositories as repo
from app.database.connection import get_db
from app.dependencies import ApiError, get_optional_session, require_session, verify_same_origin
from app.memory.memory_manager import memory_manager
from app.schemas.common import InteractionRequest, ok
from app.services.mock_llm import mock_llm
from app.simulation.relationship_system import apply_signal, level_of, to_out
from app.simulation.world_engine import get_world_engine

router = APIRouter(prefix="/api/v1", tags=["relationships"])

GIFT_ITEMS = {"咖啡", "黑咖啡", "拿铁", "小鱼干", "花", "玻璃弹珠", "饼干", "汽水", "礼物"}
CAT_ITEMS = {"小鱼干", "玻璃弹珠", "礼物"}


@router.get("/relationships")
async def get_relationships(request: Request, db: AsyncSession = Depends(get_db)):
    engine = get_world_engine()
    await engine.initialize()
    engine.touch_activity()
    sess = await get_optional_session(request, db)

    public_rows = await repo.list_relationships(db, "public")
    public = []
    for r in public_rows:
        src = engine.characters.get(r.source_id, {})
        tgt = engine.characters.get(r.target_id, {})
        out = to_out(r, tgt.get("name", r.target_id)).model_dump()
        out["source_name"] = src.get("name", r.source_id)
        out["source_color"] = src.get("appearance", {}).get("theme_color", "#00F5FF")
        out["target_color"] = tgt.get("appearance", {}).get("theme_color", "#00F5FF")
        public.append(out)

    player_rels = []
    if sess is not None:
        rows = await repo.list_relationships(db, sess.id, source_id=None)
        for r in rows:
            if r.target_id != "player":
                continue
            ch = engine.characters.get(r.source_id, {})
            out = to_out(r, "玩家").model_dump()
            out["npc_id"] = r.source_id
            out["npc_name"] = ch.get("name", r.source_id)
            out["npc_color"] = ch.get("appearance", {}).get("theme_color", "#00F5FF")
            player_rels.append(out)
    await db.commit()
    return ok({
        "npcs": [{"id": cid, "name": ch["name"], "occupation": ch.get("occupation", ""),
                  "theme_color": ch.get("appearance", {}).get("theme_color", "#00F5FF")}
                 for cid, ch in engine.characters.items()],
        "public": public, "player": player_rels,
        "has_session": sess is not None,
    })


@router.post("/interactions")
async def create_interaction(payload: InteractionRequest, request: Request, db: AsyncSession = Depends(get_db)):
    verify_same_origin(request)
    sess = await require_session(request, db)
    engine = get_world_engine()
    await engine.initialize()
    engine.touch_activity()
    npc_id = payload.npc_id
    if npc_id not in engine.characters:
        raise ApiError("NPC_NOT_FOUND", "未找到指定角色", 404)
    ch = engine.characters[npc_id]
    world = engine.world
    rng = random.Random()

    if payload.type == "talk_hint":
        return ok({"npc_id": npc_id, "quick_replies": ch.get("quick_replies", [])})

    if payload.type == "give_gift":
        item = (payload.item or "咖啡").strip()
        if item not in GIFT_ITEMS:
            raise ApiError("INVALID_ITEM", "这个物品不在可赠送列表中", 400)
        if ch.get("is_cat") and item not in CAT_ITEMS:
            reply = "（Pixel 凑近闻了闻，嫌弃地扭过头去）"
            result = {"reply": reply, "emotion": "aloof", "relationship_signal": "neutral",
                      "memory_candidate": None}
        else:
            result = mock_llm.generate_dialogue(ch, f"送你{item}", [], context={"state": {"stress": 30, "energy": 70}})
            result["relationship_signal"] = "gift"
        user_text = f"[赠送] {item}"
    elif payload.type == "pet":
        if not ch.get("is_cat"):
            raise ApiError("INVALID_INTERACTION", "只有 Pixel 喜欢被摸头", 400)
        result = {"reply": "喵～（眯起眼睛，尾巴上的蓝光一闪一闪）", "emotion": "happy",
                  "relationship_signal": "friendly",
                  "memory_candidate": {"content": "玩家轻轻摸了摸我的头。", "importance": 4}}
        user_text = "[互动] 摸了摸 Pixel 的头"
    else:  # quick_action
        result = mock_llm.generate_dialogue(ch, "你好呀", [], context={"state": {"stress": 30, "energy": 70}})
        result["relationship_signal"] = "friendly"
        user_text = "[互动] 打了个招呼"

    rel = await repo.ensure_relationship(db, sess.id, npc_id, "player",
                                         defaults={"affection": 32, "trust": 22, "respect": 38, "familiarity": 18, "conflict": 2})
    before = {"affection": rel.affection, "trust": rel.trust, "respect": rel.respect, "familiarity": rel.familiarity}
    rel, _c, _capped = await apply_signal(db, session_id=sess.id, source_id=npc_id, target_id="player",
                                          signal=result.get("relationship_signal", "neutral"), game_day=world.day, rng=rng)
    changes = {k: getattr(rel, k) - before[k] for k in before}

    memory_saved = False
    cand = result.get("memory_candidate")
    if cand and cand.get("content"):
        tags = ["gift"] if payload.type == "give_gift" else ["interaction"]
        _m, created = await memory_manager.add_private(
            db, session_id=sess.id, npc_id=npc_id, content=cand["content"], importance=int(cand.get("importance", 5)),
            memory_type="episodic", emotion=result.get("emotion", "happy"), tags=tags, game_day=world.day)
        memory_saved = created

    await repo.add_conversation(db, session_id=sess.id, npc_id=npc_id, role="user", content=user_text,
                                emotion="neutral", source="player", request_id=None, game_day=world.day, game_minute=world.minute)
    await repo.add_conversation(db, session_id=sess.id, npc_id=npc_id, role="assistant", content=result["reply"],
                                emotion=result.get("emotion", "neutral"), source="demo", request_id=None,
                                game_day=world.day, game_minute=world.minute)
    await repo.complete_task(db, sess.id, "greet_resident")
    await db.commit()
    return ok({
        "npc_id": npc_id, "type": payload.type, "reply": result["reply"], "emotion": result.get("emotion", "neutral"),
        "relationship": {"affection": rel.affection, "trust": rel.trust, "respect": rel.respect,
                         "familiarity": rel.familiarity, "conflict": rel.conflict, "level": level_of(rel.affection)[1]},
        "changes": changes, "memory_saved": memory_saved, "source": "demo",
    })
