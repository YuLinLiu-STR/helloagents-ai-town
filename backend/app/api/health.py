"""健康检查。"""
from __future__ import annotations

from datetime import datetime, timezone

from fastapi import APIRouter
from sqlalchemy import text

from app.agents.helloagents_adapter import HELLOAGENTS_INSTALLED, HELLOAGENTS_VERSION
from app.config import get_settings
from app.database.connection import get_session_factory
from app.schemas.common import ok
from app.simulation.world_engine import get_world_engine

router = APIRouter(prefix="/api", tags=["health"])


@router.get("/health")
async def health():
    settings = get_settings()
    db_status = "ok"
    try:
        factory = get_session_factory()
        async with factory() as db:
            await db.execute(text("SELECT 1"))
    except Exception:
        db_status = "error"
    engine = get_world_engine()
    return ok({
        "status": "ok" if db_status == "ok" else "degraded",
        "app": settings.app_name,
        "version": "1.0.0",
        "time": datetime.now(timezone.utc).isoformat(),
        "db": db_status,
        "world_ready": engine.initialized,
        "ai_mode": settings.ai_mode,
        "ai_status": engine.ai_status(),
        "llm_enabled": settings.llm_ready,
        "helloagents_installed": HELLOAGENTS_INSTALLED,
        "helloagents_version": HELLOAGENTS_VERSION,
        "world_mode": settings.world_mode,
    })
