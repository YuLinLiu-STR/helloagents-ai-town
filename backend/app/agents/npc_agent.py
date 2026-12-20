"""NPCAgent 实现：组合 Profile / Perception / Memory / Planner / Dialogue / Tools / Reflection。"""
from __future__ import annotations

from app.agents.base_agent import BaseNPCAgent
from app.agents.dialogue import dialogue_service
from app.agents.perception import perceive
from app.agents.planner import rule_planner
from app.agents.tools import ToolContext, tool_registry
from app.database.connection import get_session_factory
from app.memory.memory_manager import memory_manager


class NPCAgentImpl(BaseNPCAgent):
    def __init__(self, npc_id: str, engine):
        self.npc_id = npc_id
        self.engine = engine

    @property
    def character(self) -> dict:
        return self.engine.characters[self.npc_id]

    async def perceive(self) -> dict:
        return perceive(self.engine, self.npc_id)

    async def plan(self, context: dict | None = None) -> dict:
        npc = self.engine.npcs[self.npc_id]
        active = self.engine.event_system.public_active(self.engine.world)
        explanation = rule_planner.explain(npc, self.character, active)
        return {"action": npc.action, "target_id": npc.target_id, "source": npc.decision_source,
                "reason": explanation, "state_machine": npc.action}

    async def chat(self, session_id: str, message: str, **kwargs) -> dict:
        return await dialogue_service.send(
            session_id=session_id, request_id=kwargs.get("request_id", ""), npc_id=self.npc_id,
            message=message, client_ip=kwargs.get("client_ip", "unknown"),
        )

    async def social_interact(self, target_npc_id: str) -> dict:
        """NPC 间交流由世界引擎统一调度；这里提供当前公共关系查询。"""
        factory = get_session_factory()
        async with factory() as db:
            from app.database import repositories as repo
            rel = await repo.get_relationship(db, "public", self.npc_id, target_npc_id)
        return {"source": self.npc_id, "target": target_npc_id,
                "affection": rel.affection if rel else 0, "trust": rel.trust if rel else 0}

    async def reflect(self) -> str:
        from app.agents import reflection
        factory = get_session_factory()
        npc = self.engine.npcs[self.npc_id]
        async with factory() as db:
            mems = await memory_manager.list_public(db, self.npc_id, limit=10)
            actions = await repo.recent_actions(db, self.npc_id, limit=20)
        return reflection.build_diary(self.character, self.engine.world, mems, actions)

    async def get_public_state(self) -> dict:
        return self.engine._npc_public(self.engine.npcs[self.npc_id])

    def tool_context(self, session_id: str) -> ToolContext:
        ctx = ToolContext(engine=self.engine, session_id=session_id, npc_id=self.npc_id)
        ctx.cache[("memories",)] = []
        return ctx

    def available_tools(self) -> list[dict]:
        return tool_registry.schemas()
