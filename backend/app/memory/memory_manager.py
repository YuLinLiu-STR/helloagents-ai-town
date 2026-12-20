"""长期记忆管理：私人记忆（会话隔离）与公共世界记忆。"""
from __future__ import annotations

import logging

from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import repositories as repo
from app.database.models import Memory
from app.memory import retrieval
from app.memory.scoring import tokenize

logger = logging.getLogger(__name__)

MAX_PRIVATE_PER_NPC = 100
MAX_PUBLIC_PER_NPC = 80


class MemoryManager:
    async def add_private(self, db: AsyncSession, *, session_id: str, npc_id: str, content: str, importance: int = 5,
                          memory_type: str = "semantic", emotion: str = "neutral", tags: list[str] | None = None,
                          game_day: int = 1) -> tuple[Memory, bool]:
        """新增私人记忆；重复内容自动合并。返回 (记忆, 是否新建)。"""
        content = content.strip()[:380]
        tags = tags or []
        existing = await repo.list_memories(db, scope="private", session_id=session_id, npc_id=npc_id, limit=MAX_PRIVATE_PER_NPC)
        for m in existing:
            if m.content == content:
                m.importance = max(m.importance, min(10, importance))
                m.game_day = game_day
                await db.flush()
                return m, False
            # 近似重复：高度相似的内容合并
            a, b = tokenize(m.content), tokenize(content)
            if a and b and len(a & b) / max(1, min(len(a), len(b))) >= 0.85:
                if importance >= m.importance:
                    m.content = content
                    m.importance = min(10, importance)
                await db.flush()
                return m, False
        mem = await repo.add_memory(db, scope="private", session_id=session_id, npc_id=npc_id, memory_type=memory_type,
                                    content=content, importance=max(1, min(10, importance)), emotion=emotion,
                                    tags=tags, game_day=game_day)
        # 超过上限时淘汰重要度最低、最旧的记忆
        if len(existing) + 1 > MAX_PRIVATE_PER_NPC:
            worst = sorted(existing, key=lambda m: (m.importance, m.created_at))[0]
            await db.execute(delete(Memory).where(Memory.id == worst.id))
        await db.flush()
        return mem, True

    async def add_public(self, db: AsyncSession, *, npc_id: str, content: str, importance: int = 4,
                         memory_type: str = "episodic", emotion: str = "neutral", tags: list[str] | None = None,
                         game_day: int = 1) -> tuple[Memory, bool]:
        content = content.strip()[:380]
        existing = await repo.list_memories(db, scope="public", session_id="public", npc_id=npc_id, limit=MAX_PUBLIC_PER_NPC)
        for m in existing:
            if m.content == content:
                m.importance = max(m.importance, min(10, importance))
                await db.flush()
                return m, False
        mem = await repo.add_memory(db, scope="public", session_id="public", npc_id=npc_id, memory_type=memory_type,
                                    content=content, importance=max(1, min(10, importance)), emotion=emotion,
                                    tags=tags or [], game_day=game_day)
        if len(existing) + 1 > MAX_PUBLIC_PER_NPC:
            worst = sorted(existing, key=lambda m: (m.importance, m.created_at))[0]
            await db.execute(delete(Memory).where(Memory.id == worst.id))
        await db.flush()
        return mem, True

    async def retrieve_private(self, db: AsyncSession, *, session_id: str, npc_id: str, query: str,
                               top_k: int = retrieval.MAX_RETRIEVE) -> list[Memory]:
        mems = await repo.list_memories(db, scope="private", session_id=session_id, npc_id=npc_id, limit=MAX_PRIVATE_PER_NPC)
        return [m for m, _ in retrieval.retrieve(mems, query, top_k=top_k)]

    async def retrieve_public(self, db: AsyncSession, *, npc_id: str, query: str, top_k: int = 3) -> list[Memory]:
        mems = await repo.list_memories(db, scope="public", session_id="public", npc_id=npc_id, limit=MAX_PUBLIC_PER_NPC)
        return [m for m, _ in retrieval.retrieve(mems, query, top_k=top_k)]

    async def list_public(self, db: AsyncSession, npc_id: str, limit: int = 20) -> list[Memory]:
        mems = await repo.list_memories(db, scope="public", session_id="public", npc_id=npc_id, limit=MAX_PUBLIC_PER_NPC)
        return [m for m, _ in retrieval.rank_all(mems)][:limit]

    async def all_for_npc(self, db: AsyncSession, npc_id: str) -> list[Memory]:
        res = await db.execute(select(Memory).where(Memory.npc_id == npc_id).order_by(Memory.created_at.desc()))
        return list(res.scalars().all())


memory_manager = MemoryManager()
