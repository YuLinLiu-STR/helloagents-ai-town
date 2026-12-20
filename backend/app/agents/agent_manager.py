"""Agent Manager：加载角色配置、管理 Agent 生命周期、调度对话与模型调用。"""
from __future__ import annotations

import logging

from app.agents.npc_agent import NPCAgentImpl
from app.config import get_settings
from app.simulation.world_engine import get_world_engine

logger = logging.getLogger(__name__)


class AgentManager:
    def __init__(self):
        self._agents: dict[str, NPCAgentImpl] = {}
        self._engine = None

    async def ensure_ready(self) -> None:
        engine = get_world_engine()
        if not engine.initialized:
            await engine.initialize()
        if self._engine is not engine or set(self._agents) != set(engine.characters):
            self._engine = engine
            self._agents = {cid: NPCAgentImpl(cid, engine) for cid in engine.characters}

    def get(self, npc_id: str) -> NPCAgentImpl | None:
        return self._agents.get(npc_id)

    def all(self) -> list[NPCAgentImpl]:
        return list(self._agents.values())

    @property
    def mode(self) -> str:
        return get_settings().ai_mode


agent_manager = AgentManager()
