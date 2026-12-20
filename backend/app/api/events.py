"""手机消息、个人任务、小镇新闻与 NPC 日记接口。"""
from __future__ import annotations

from fastapi import APIRouter, Depends, Request
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import repositories as repo
from app.database.connection import get_db
from app.database.models import NpcDiary
from app.dependencies import get_optional_session, require_session
from app.schemas.common import ok
from app.simulation.time_system import fmt_hm, weekday_name
from app.simulation.world_engine import get_world_engine

router = APIRouter(prefix="/api/v1", tags=["events"])


@router.get("/messages")
async def get_messages(request: Request, db: AsyncSession = Depends(get_db)):
    sess = await require_session(request, db)
    engine = get_world_engine()
    rows = await repo.list_messages(db, sess.id, limit=60)
    out = []
    for m in rows:
        sender = engine.characters.get(m.npc_id, {}).get("name") if m.npc_id != "system" else "霓虹小镇"
        out.append({
            "id": m.id, "npc_id": m.npc_id, "sender_name": sender or "系统", "kind": m.kind,
            "content": m.content, "read": m.read,
            "game_day": m.game_day, "game_time": fmt_hm(m.game_minute),
            "created_at": m.created_at.isoformat() if m.created_at else "",
        })
    await db.commit()
    return ok({"messages": out, "unread": sum(1 for m in out if not m["read"])})


@router.get("/tasks")
async def get_tasks(request: Request, db: AsyncSession = Depends(get_db)):
    sess = await require_session(request, db)
    rows = await repo.list_tasks(db, sess.id)
    out = [{
        "id": t.id, "task_key": t.task_key, "title": t.title, "description": t.description,
        "status": t.status, "progress": t.progress, "game_day": t.game_day,
        "created_at": t.created_at.isoformat() if t.created_at else "",
    } for t in rows]
    await db.commit()
    return ok({"tasks": out})


@router.get("/news")
async def get_news(request: Request, db: AsyncSession = Depends(get_db)):
    engine = get_world_engine()
    await engine.initialize()
    engine.touch_activity()
    rows = await repo.list_news(db, limit=40)
    news = [{
        "id": n.id, "category": n.category, "title": n.title, "summary": n.summary, "content": n.content,
        "event_id": n.event_id, "game_day": n.game_day,
        "created_at": n.created_at.isoformat() if n.created_at else "",
    } for n in rows]
    daily_rows = [n for n in news if n["category"] == "日报"]
    w = engine.world
    paper = daily_rows[0] if daily_rows else None
    await db.commit()
    return ok({
        "news": news,
        "daily": paper,
        "today": {"day": w.day, "weekday": weekday_name(w.day), "weather_label": engine.stats_payload()["weather_label"]},
    })


@router.get("/diaries")
async def get_diaries(request: Request, db: AsyncSession = Depends(get_db)):
    """NPC 日记：公共日记所有人可见，私人日记仅会话本人可见。"""
    sess = await get_optional_session(request, db)
    stmt = select(NpcDiary).where(NpcDiary.session_id == "public")
    if sess is not None:
        stmt = select(NpcDiary).where((NpcDiary.session_id == "public") | (NpcDiary.session_id == sess.id))
    res = await db.execute(stmt.order_by(NpcDiary.id.desc()).limit(30))
    engine = get_world_engine()
    out = [{
        "id": d.id, "npc_id": d.npc_id, "npc_name": engine.characters.get(d.npc_id, {}).get("name", d.npc_id),
        "scope": "private" if d.session_id != "public" else "public", "content": d.content, "game_day": d.game_day,
        "created_at": d.created_at.isoformat() if d.created_at else "",
    } for d in res.scalars().all()]
    await db.commit()
    return ok({"diaries": out})
