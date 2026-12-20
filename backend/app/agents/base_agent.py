"""NPCAgent 抽象接口（目标架构），具体实现由 NPCAgentImpl 提供。"""
from __future__ import annotations

from abc import ABC, abstractmethod


class BaseNPCAgent(ABC):
    npc_id: str

    @abstractmethod
    async def perceive(self) -> dict:
        ...

    @abstractmethod
    async def plan(self, context: dict | None = None) -> dict:
        ...

    @abstractmethod
    async def chat(self, session_id: str, message: str, **kwargs) -> dict:
        ...

    @abstractmethod
    async def social_interact(self, target_npc_id: str) -> dict:
        ...

    @abstractmethod
    async def reflect(self) -> str:
        ...

    @abstractmethod
    async def get_public_state(self) -> dict:
        ...
