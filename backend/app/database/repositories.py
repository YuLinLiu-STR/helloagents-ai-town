"""数据访问层：封装常用查询，供 API、模拟引擎与 Agent 使用。"""
from __future__ import annotations

import json
from datetime import datetime, timedelta, timezone

from sqlalchemy import delete, func, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.database.models import (
    Conversation,
    LlmUsage,
    Memory,
    Message,
    NpcAction,
    NpcDiary,
    NpcState,
    PlayerTask,
    ProcessedRequest,
    Relationship,
    Session,
    WorldEvent,
    WorldNews,
    WorldState,
    utcnow,
)

PUBLIC = "public"


# ---------------------------------------------------------------------------
# 会话
# ---------------------------------------------------------------------------
async def create_session(db: AsyncSession, session_id: str, token_hash: str, nickname: str, ttl_hours: int) -> Session:
    now = utcnow()
    s = Session(
        id=session_id, token_hash=token_hash, nickname=nickname,
        created_at=now, last_seen_at=now, expires_at=now + timedelta(hours=ttl_hours),
    )
    db.add(s)
    await db.flush()
    return s


async def get_session_by_token_hash(db: AsyncSession, token_hash: str) -> Session | None:
    res = await db.execute(select(Session).where(Session.token_hash == token_hash))
    return res.scalar_one_or_none()


async def get_session_by_id(db: AsyncSession, session_id: str) -> Session | None:
    return await db.get(Session, session_id)


async def touch_session(db: AsyncSession, session: Session, ttl_hours: int) -> None:
    now = utcnow()
    session.last_seen_at = now
    session.expires_at = now + timedelta(hours=ttl_hours)


async def delete_session_data(db: AsyncSession, session_id: str) -> None:
    for model in (Conversation, Memory, Message, PlayerTask, ProcessedRequest, Relationship, NpcDiary):
        await db.execute(delete(model).where(model.session_id == session_id))
    await db.execute(delete(Session).where(Session.id == session_id))
    await db.flush()


async def cleanup_expired_sessions(db: AsyncSession) -> int:
    res = await db.execute(select(Session.id).where(Session.expires_at < utcnow()))
    ids = [r[0] for r in res.all()]
    for sid in ids:
        await delete_session_data(db, sid)
    await db.flush()
    return len(ids)


async def count_active_sessions(db: AsyncSession) -> int:
    res = await db.execute(select(func.count()).select_from(Session).where(Session.expires_at > utcnow()))
    return int(res.scalar() or 0)


# ---------------------------------------------------------------------------
# 世界
# ---------------------------------------------------------------------------
async def get_world(db: AsyncSession) -> WorldState | None:
    return await db.get(WorldState, 1)


async def create_world(db: AsyncSession, day: int, minute: int, weather: str, next_weather: str) -> WorldState:
    w = WorldState(id=1, revision=1, day=day, minute=minute, weather=weather, next_weather=next_weather,
                   weather_until_minute=day * 1440 + minute + 45, stats_day=day)
    db.add(w)
    await db.flush()
    return w


# ---------------------------------------------------------------------------
# NPC
# ---------------------------------------------------------------------------
async def get_npc_states(db: AsyncSession) -> list[NpcState]:
    res = await db.execute(select(NpcState))
    return list(res.scalars().all())


async def get_npc_state(db: AsyncSession, npc_id: str) -> NpcState | None:
    return await db.get(NpcState, npc_id)


async def add_action_log(db: AsyncSession, npc_id: str, action: str, scene_id: str, target_id: str | None,
                         status: str, summary: str, emotion: str, speech: str, game_day: int, game_minute: int) -> NpcAction:
    log = NpcAction(npc_id=npc_id, action=action, scene_id=scene_id, target_id=target_id, status=status,
                    summary=summary, emotion=emotion, speech=speech, game_day=game_day, game_minute=game_minute)
    db.add(log)
    await db.flush()
    return log


async def recent_actions(db: AsyncSession, npc_id: str, limit: int = 20) -> list[NpcAction]:
    res = await db.execute(
        select(NpcAction).where(NpcAction.npc_id == npc_id).order_by(NpcAction.created_at.desc(), NpcAction.id.desc()).limit(limit)
    )
    return list(reversed(res.scalars().all()))


async def cleanup_old_actions(db: AsyncSession, days: int) -> int:
    cutoff = utcnow() - timedelta(days=days)
    res = await db.execute(delete(NpcAction).where(NpcAction.created_at < cutoff))
    return int(res.rowcount or 0)


# ---------------------------------------------------------------------------
# 记忆
# ---------------------------------------------------------------------------
async def add_memory(db: AsyncSession, *, scope: str, session_id: str, npc_id: str, memory_type: str, content: str,
                     importance: int, emotion: str, tags: list[str], game_day: int) -> Memory:
    m = Memory(scope=scope, session_id=session_id, npc_id=npc_id, memory_type=memory_type, content=content,
               importance=importance, emotion=emotion, tags=json.dumps(tags, ensure_ascii=False), game_day=game_day)
    db.add(m)
    await db.flush()
    return m


async def list_memories(db: AsyncSession, *, scope: str, session_id: str, npc_id: str, limit: int = 100) -> list[Memory]:
    res = await db.execute(
        select(Memory).where(Memory.scope == scope, Memory.session_id == session_id, Memory.npc_id == npc_id)
        .order_by(Memory.importance.desc(), Memory.created_at.desc()).limit(limit)
    )
    return list(res.scalars().all())


async def count_memories(db: AsyncSession, *, scope: str, session_id: str, npc_id: str) -> int:
    res = await db.execute(
        select(func.count()).select_from(Memory).where(Memory.scope == scope, Memory.session_id == session_id, Memory.npc_id == npc_id)
    )
    return int(res.scalar() or 0)


# ---------------------------------------------------------------------------
# 关系
# ---------------------------------------------------------------------------
async def get_relationship(db: AsyncSession, session_id: str, source_id: str, target_id: str) -> Relationship | None:
    res = await db.execute(
        select(Relationship).where(Relationship.session_id == session_id, Relationship.source_id == source_id,
                                   Relationship.target_id == target_id)
    )
    return res.scalar_one_or_none()


async def list_relationships(db: AsyncSession, session_id: str, source_id: str | None = None) -> list[Relationship]:
    stmt = select(Relationship).where(Relationship.session_id == session_id)
    if source_id:
        stmt = stmt.where(Relationship.source_id == source_id)
    res = await db.execute(stmt)
    return list(res.scalars().all())


async def ensure_relationship(db: AsyncSession, session_id: str, source_id: str, target_id: str,
                              defaults: dict | None = None) -> Relationship:
    rel = await get_relationship(db, session_id, source_id, target_id)
    if rel is None:
        d = defaults or {}
        rel = Relationship(
            session_id=session_id, source_id=source_id, target_id=target_id,
            affection=d.get("affection", 25), trust=d.get("trust", 18), respect=d.get("respect", 30),
            familiarity=d.get("familiarity", 12), conflict=d.get("conflict", 0),
        )
        db.add(rel)
        await db.flush()
    return rel


# ---------------------------------------------------------------------------
# 对话
# ---------------------------------------------------------------------------
async def add_conversation(db: AsyncSession, *, session_id: str, npc_id: str, role: str, content: str, emotion: str,
                           source: str, request_id: str | None, game_day: int, game_minute: int) -> Conversation:
    c = Conversation(session_id=session_id, npc_id=npc_id, role=role, content=content, emotion=emotion, source=source,
                     request_id=request_id, game_day=game_day, game_minute=game_minute)
    db.add(c)
    await db.flush()
    return c


async def recent_conversations(db: AsyncSession, session_id: str, npc_id: str, limit: int = 10) -> list[Conversation]:
    res = await db.execute(
        select(Conversation).where(Conversation.session_id == session_id, Conversation.npc_id == npc_id)
        .order_by(Conversation.created_at.desc(), Conversation.id.desc()).limit(limit)
    )
    rows = list(res.scalars().all())
    return list(reversed(rows))


# ---------------------------------------------------------------------------
# 请求去重
# ---------------------------------------------------------------------------
async def get_processed_request(db: AsyncSession, session_id: str, request_id: str) -> ProcessedRequest | None:
    res = await db.execute(
        select(ProcessedRequest).where(ProcessedRequest.session_id == session_id, ProcessedRequest.request_id == request_id)
    )
    return res.scalar_one_or_none()


async def save_processed_request(db: AsyncSession, session_id: str, request_id: str, response: dict) -> None:
    db.add(ProcessedRequest(session_id=session_id, request_id=request_id, response_json=json.dumps(response, ensure_ascii=False)))
    await db.flush()


# ---------------------------------------------------------------------------
# 世界事件 / 新闻 / 消息 / 任务 / 日记
# ---------------------------------------------------------------------------
async def add_world_event(db: AsyncSession, **kwargs) -> WorldEvent:
    ev = WorldEvent(**kwargs)
    db.add(ev)
    await db.flush()
    return ev


async def get_active_world_event(db: AsyncSession) -> WorldEvent | None:
    res = await db.execute(select(WorldEvent).where(WorldEvent.status == "active").order_by(WorldEvent.id.desc()).limit(1))
    return res.scalar_one_or_none()


async def recent_world_events(db: AsyncSession, limit: int = 20) -> list[WorldEvent]:
    res = await db.execute(select(WorldEvent).order_by(WorldEvent.id.desc()).limit(limit))
    return list(res.scalars().all())


async def add_news(db: AsyncSession, category: str, title: str, summary: str, content: str, event_id: str | None, game_day: int) -> WorldNews:
    n = WorldNews(category=category, title=title, summary=summary, content=content, event_id=event_id, game_day=game_day)
    db.add(n)
    await db.flush()
    return n


async def list_news(db: AsyncSession, limit: int = 30) -> list[WorldNews]:
    res = await db.execute(select(WorldNews).order_by(WorldNews.id.desc()).limit(limit))
    return list(res.scalars().all())


async def add_message(db: AsyncSession, *, session_id: str, npc_id: str, content: str, kind: str, game_day: int, game_minute: int) -> Message:
    m = Message(session_id=session_id, npc_id=npc_id, content=content, kind=kind, game_day=game_day, game_minute=game_minute)
    db.add(m)
    await db.flush()
    return m


async def list_messages(db: AsyncSession, session_id: str, limit: int = 50) -> list[Message]:
    res = await db.execute(select(Message).where(Message.session_id == session_id).order_by(Message.id.desc()).limit(limit))
    return list(reversed(res.scalars().all()))


async def add_task(db: AsyncSession, session_id: str, task_key: str, title: str, description: str, game_day: int) -> PlayerTask:
    t = PlayerTask(session_id=session_id, task_key=task_key, title=title, description=description, game_day=game_day)
    db.add(t)
    await db.flush()
    return t


async def list_tasks(db: AsyncSession, session_id: str) -> list[PlayerTask]:
    res = await db.execute(select(PlayerTask).where(PlayerTask.session_id == session_id).order_by(PlayerTask.id.desc()))
    return list(res.scalars().all())


async def complete_task(db: AsyncSession, session_id: str, task_key: str) -> bool:
    res = await db.execute(
        select(PlayerTask).where(PlayerTask.session_id == session_id, PlayerTask.task_key == task_key,
                                 PlayerTask.status == "active")
    )
    tasks = list(res.scalars().all())
    if not tasks:
        return False
    for t in tasks:
        t.status = "done"
        t.progress = 100
        t.completed_at = utcnow()
    await db.flush()
    return True


async def add_diary(db: AsyncSession, npc_id: str, session_id: str, content: str, game_day: int) -> NpcDiary:
    d = NpcDiary(npc_id=npc_id, session_id=session_id, content=content, game_day=game_day)
    db.add(d)
    await db.flush()
    return d


# ---------------------------------------------------------------------------
# 大模型用量
# ---------------------------------------------------------------------------
async def add_llm_usage(db: AsyncSession, *, model: str, call_type: str, session_id: str | None, input_tokens: int,
                        output_tokens: int, latency_ms: int, success: bool, used_fallback: bool) -> None:
    db.add(LlmUsage(model=model, call_type=call_type, session_id=session_id, input_tokens=input_tokens,
                    output_tokens=output_tokens, latency_ms=latency_ms, success=success, used_fallback=used_fallback))
    await db.flush()


async def daily_usage_totals(db: AsyncSession) -> dict:
    now = datetime.now(timezone.utc)
    start = now.replace(hour=0, minute=0, second=0, microsecond=0)
    res = await db.execute(
        select(func.count(), func.coalesce(func.sum(LlmUsage.input_tokens), 0), func.coalesce(func.sum(LlmUsage.output_tokens), 0))
        .where(LlmUsage.created_at >= start)
    )
    row = res.one()
    return {"requests": int(row[0] or 0), "input_tokens": int(row[1] or 0), "output_tokens": int(row[2] or 0)}
