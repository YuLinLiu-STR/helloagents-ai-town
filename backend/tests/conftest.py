"""pytest 公共夹具：每个测试模块使用独立的临时 SQLite 数据库与独立应用实例。"""
from __future__ import annotations

import os
import sys
from contextlib import asynccontextmanager
from pathlib import Path

import pytest
import pytest_asyncio
from httpx import ASGITransport, AsyncClient

BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

BASE_ENV = {
    "APP_ENV": "development",
    "DEBUG": "true",
    "LLM_ENABLED": "false",
    "LLM_API_KEY": "",
    "LLM_BASE_URL": "",
    "LLM_MODEL": "",
    "WORLD_PAUSE_WHEN_IDLE": "false",
    "WORLD_TIME_SCALE": "60",
    "WORLD_TICK_INTERVAL_SECONDS": "60",
    "WORLD_SAVE_INTERVAL_SECONDS": "3600",
    "NPC_SOCIAL_INTERVAL_SECONDS": "180",
    "SESSION_COOKIE_SECURE": "false",
    "SESSION_CHAT_PER_MINUTE": "50",
    "SESSION_CHAT_PER_HOUR": "500",
    "IP_CHAT_PER_MINUTE": "200",
    "LOG_LEVEL": "WARNING",
    "LOG_CHAT_CONTENT": "false",
}


def reset_globals() -> None:
    from app.config import reset_settings_cache
    from app.services.llm_service import reset_llm_service
    from app.services.rate_limit import rate_limiter
    from app.simulation.location_graph import get_location_graph
    from app.simulation.world_engine import reset_world_engine

    reset_settings_cache()
    reset_llm_service()
    reset_world_engine()
    rate_limiter.reset()
    get_location_graph.cache_clear()


@asynccontextmanager
async def app_client(tmp_path: Path, **env):
    """启动一个隔离的应用实例（独立数据库）并返回 AsyncClient。"""
    from app.database.connection import dispose_engine

    values = dict(BASE_ENV)
    values["DATABASE_URL"] = f"sqlite+aiosqlite:///{(tmp_path / 'test.db').as_posix()}"
    values.update({k: str(v) for k, v in env.items()})
    for k, v in values.items():
        os.environ[k] = v
    reset_globals()
    await dispose_engine()
    from app.main import create_app
    from app.simulation.world_engine import get_world_engine

    app = create_app()
    async with app.router.lifespan_context(app):
        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://localhost:8080") as client:
            yield client, get_world_engine()
    await dispose_engine()
    reset_globals()


@pytest_asyncio.fixture
async def api(tmp_path):
    """默认开发配置的应用客户端。"""
    async with app_client(tmp_path) as (client, engine):
        yield client, engine


async def create_session(client: AsyncClient, nickname: str | None = None) -> dict:
    r = await client.post("/api/v1/sessions", json={"nickname": nickname} if nickname else {})
    assert r.status_code == 200, r.text
    return r.json()["data"]


def dialogue_payload(npc_id: str, message: str, request_id: str) -> dict:
    return {"request_id": request_id, "npc_id": npc_id, "message": message}
