"""世界状态、统计与事件记录接口。"""
from __future__ import annotations

from datetime import datetime, timezone

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import get_settings
from app.database import repositories as repo
from app.database.connection import get_db
from app.schemas.common import ok
from app.simulation.time_system import fmt_hm
from app.simulation.world_engine import get_world_engine

router = APIRouter(prefix="/api/v1/world", tags=["world"])

EVENT_ICONS = {
    "coffee_broken": "coffee", "urgent_meeting": "meeting", "sudden_rain": "rain", "music_show": "music",
    "lost_cat": "cat", "low_battery": "battery", "power_outage": "power", "new_coffee": "cup",
}


@router.get("")
async def get_world():
    engine = get_world_engine()
    await engine.initialize()
    engine.touch_activity()
    return ok(engine.world_payload())


@router.get("/stats")
async def get_world_stats():
    engine = get_world_engine()
    await engine.initialize()
    engine.touch_activity()
    return ok(engine.stats_payload())


@router.get("/events")
async def get_world_events(db: AsyncSession = Depends(get_db)):
    engine = get_world_engine()
    await engine.initialize()
    engine.touch_activity()
    active = engine.event_system.public_active(engine.world)
    rows = await repo.recent_world_events(db, limit=20)
    events = []
    for r in rows:
        events.append({
            "id": r.id, "event_id": r.event_id, "name": r.name, "status": r.status,
            "announcement": r.announcement, "game_day": r.game_day,
            "start_time": fmt_hm(r.start_minute % 1440), "end_time": fmt_hm(r.end_minute % 1440),
            "start_minute": r.start_minute, "end_minute": r.end_minute,
            "started_at": r.started_at.isoformat() if r.started_at else "",
            "ended_at": r.ended_at.isoformat() if r.ended_at else None,
            "icon": EVENT_ICONS.get(r.event_id, "spark"),
        })
    return ok({
        "active": [{
            "id": active["event_id"], "name": active["name"], "announcement": active["announcement"],
            "icon": active.get("icon", "spark"), "effects": active["effects"],
            "remaining_minutes": active["remaining_minutes"],
        }] if active else [],
        "events": events,
    })
