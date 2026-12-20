"""NPC 资料、状态、观察器、记忆与日程接口。"""
from __future__ import annotations

from fastapi import APIRouter, Depends, Request
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.helpers import build_inspector, memories_for, npc_profile, npc_state
from app.database.connection import get_db
from app.dependencies import ApiError, get_optional_session
from app.schemas.common import ok
from app.simulation.world_engine import get_world_engine

router = APIRouter(prefix="/api/v1/npcs", tags=["npcs"])


def _ensure_npc(engine, npc_id: str) -> None:
    if npc_id not in engine.characters:
        raise ApiError("NPC_NOT_FOUND", "未找到指定角色", 404)


@router.get("")
async def list_npcs(request: Request, db: AsyncSession = Depends(get_db)):
    engine = get_world_engine()
    await engine.initialize()
    engine.touch_activity()
    out = []
    for cid, ch in engine.characters.items():
        npc = engine.npcs[cid]
        out.append({"profile": npc_profile(ch), "state": npc_state(engine, npc)})
    return ok({"npcs": out, "revision": engine.world.revision})


@router.get("/{npc_id}")
async def get_npc(npc_id: str, request: Request, db: AsyncSession = Depends(get_db)):
    engine = get_world_engine()
    await engine.initialize()
    engine.touch_activity()
    _ensure_npc(engine, npc_id)
    ch = engine.characters[npc_id]
    return ok({
        "profile": npc_profile(ch), "state": npc_state(engine, engine.npcs[npc_id]),
        "schedule": engine.schedule_items(npc_id),
        "quick_replies": ch.get("quick_replies", []),
    })


@router.get("/{npc_id}/inspector")
async def get_inspector(npc_id: str, request: Request, db: AsyncSession = Depends(get_db)):
    engine = get_world_engine()
    await engine.initialize()
    engine.touch_activity()
    _ensure_npc(engine, npc_id)
    sess = await get_optional_session(request, db)
    data = await build_inspector(engine, db, npc_id, sess.id if sess else None)
    await db.commit()
    return ok(data)


@router.get("/{npc_id}/memories")
async def get_memories(npc_id: str, request: Request, db: AsyncSession = Depends(get_db)):
    engine = get_world_engine()
    await engine.initialize()
    engine.touch_activity()
    _ensure_npc(engine, npc_id)
    sess = await get_optional_session(request, db)
    data = await memories_for(engine, db, npc_id, sess.id if sess else None, limit=30)
    await db.commit()
    return ok(data)


@router.get("/{npc_id}/schedule")
async def get_schedule(npc_id: str, request: Request):
    engine = get_world_engine()
    await engine.initialize()
    engine.touch_activity()
    _ensure_npc(engine, npc_id)
    return ok({"npc_id": npc_id, "day": engine.world.day,
               "current_time": f"{engine.world.minute // 60:02d}:{engine.world.minute % 60:02d}",
               "schedule": engine.schedule_items(npc_id)})
