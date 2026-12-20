"""异步数据库连接、PRAGMA 设置与初始化/迁移。"""
from __future__ import annotations

import logging
from collections.abc import AsyncIterator

from sqlalchemy import event, text
from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession, async_sessionmaker, create_async_engine

from app.config import get_settings
from app.database.models import Base, SchemaMigration

logger = logging.getLogger(__name__)

_engine: AsyncEngine | None = None
_session_factory: async_sessionmaker[AsyncSession] | None = None

# 版本迁移列表：第一版建表后预留结构升级入口
MIGRATIONS: list[tuple[int, str, list[str]]] = [
    (1, "baseline_indexes", [
        "CREATE INDEX IF NOT EXISTS ix_memories_scope_session_npc ON memories(scope, session_id, npc_id)",
        "CREATE INDEX IF NOT EXISTS ix_world_events_status ON world_events(status, event_id)",
        "CREATE INDEX IF NOT EXISTS ix_messages_session_created ON messages(session_id, created_at)",
        "CREATE INDEX IF NOT EXISTS ix_player_tasks_session ON player_tasks(session_id, status)",
        "CREATE INDEX IF NOT EXISTS ix_llm_usage_created ON llm_usage(created_at)",
    ]),
]


def _configure_sqlite(dbapi_connection, _connection_record):
    cursor = dbapi_connection.cursor()
    try:
        cursor.execute("PRAGMA journal_mode=WAL")
        cursor.execute("PRAGMA busy_timeout=5000")
        cursor.execute("PRAGMA synchronous=NORMAL")
        cursor.execute("PRAGMA foreign_keys=ON")
    finally:
        cursor.close()


def create_engine_for(url: str) -> AsyncEngine:
    kwargs: dict = {"echo": False, "future": True}
    if url.startswith("sqlite"):
        kwargs["connect_args"] = {"timeout": 30}
    eng = create_async_engine(url, **kwargs)
    if url.startswith("sqlite"):
        event.listen(eng.sync_engine, "connect", _configure_sqlite)
    return eng


def get_engine() -> AsyncEngine:
    global _engine, _session_factory
    if _engine is None:
        settings = get_settings()
        _engine = create_engine_for(settings.database_url)
        _session_factory = async_sessionmaker(_engine, expire_on_commit=False, class_=AsyncSession)
    return _engine


def get_session_factory() -> async_sessionmaker[AsyncSession]:
    get_engine()
    assert _session_factory is not None
    return _session_factory


async def dispose_engine() -> None:
    global _engine, _session_factory
    if _engine is not None:
        await _engine.dispose()
    _engine = None
    _session_factory = None


async def init_db(engine: AsyncEngine | None = None) -> None:
    """创建所有表并执行版本迁移。"""
    eng = engine or get_engine()
    async with eng.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
        for version, name, statements in MIGRATIONS:
            row = await conn.execute(text("SELECT version FROM schema_migrations WHERE version=:v"), {"v": version})
            if row.first() is None:
                for stmt in statements:
                    await conn.execute(text(stmt))
                await conn.execute(
                    text("INSERT INTO schema_migrations (version, name, applied_at) VALUES (:v, :n, CURRENT_TIMESTAMP)"),
                    {"v": version, "n": name},
                )
    logger.info("database initialized")


async def get_db() -> AsyncIterator[AsyncSession]:
    factory = get_session_factory()
    async with factory() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise
