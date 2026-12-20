"""Agent 工具集：固定参数结构，受限访问世界状态与当前会话记忆。

不提供任何系统命令、数据库语句、文件读写、服务器配置或其他游客数据查询能力。
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Callable

from app.memory.memory_manager import memory_manager
from app.simulation.npc_system import ACTION_SPOTS
from app.simulation.time_system import action_label, fmt_hm, period_label, period_of, weather_label

ACTION_WHITELIST = {
    "idle", "walk", "work", "sit", "eat", "drink_coffee", "rest", "talk", "read", "use_computer",
    "play_music", "observe", "sleep", "free_time", "charge", "meeting", "attend_meeting",
    "inspect_server", "repair_coffee", "find_shelter", "watch_show", "search_cat", "promote_coffee",
}


@dataclass
class ToolContext:
    """单次工具调用的受限上下文：只允许访问本会话与本 NPC 的公开/私人数据。"""
    engine: Any
    session_id: str
    npc_id: str
    db: Any = None
    cache: dict = field(default_factory=dict)


@dataclass
class AgentTool:
    name: str
    description: str
    parameters: dict
    handler: Callable[[ToolContext, dict], Any]

    def to_schema(self) -> dict:
        return {"name": self.name, "description": self.description, "parameters": self.parameters}


class ToolRegistry:
    def __init__(self) -> None:
        self._tools: dict[str, AgentTool] = {}
        self._register_builtin()

    def register(self, tool: AgentTool) -> None:
        self._tools[tool.name] = tool

    def get(self, name: str) -> AgentTool | None:
        return self._tools.get(name)

    def schemas(self) -> list[dict]:
        return [t.to_schema() for t in self._tools.values()]

    def execute(self, name: str, args: dict, ctx: ToolContext) -> Any:
        tool = self._tools.get(name)
        if tool is None:
            raise ValueError(f"工具不存在或不允许调用: {name}")
        return tool.handler(ctx, args or {})

    # ------------------------------------------------------------------
    def _register_builtin(self) -> None:
        self.register(AgentTool("get_current_time", "获取当前游戏时间", {"type": "object", "properties": {}}, self._current_time))
        self.register(AgentTool("get_weather", "获取当前天气", {"type": "object", "properties": {}}, self._weather))
        self.register(AgentTool("get_location", "获取 NPC 当前所在地点", {"type": "object", "properties": {}}, self._location))
        self.register(AgentTool("get_nearby_npcs", "获取同一场景内的其他 NPC", {"type": "object", "properties": {}}, self._nearby))
        self.register(AgentTool("get_public_events", "获取当前公共事件", {"type": "object", "properties": {}}, self._events))
        self.register(AgentTool("recall_memory", "检索当前会话中与该 NPC 相关的记忆",
                                {"type": "object", "properties": {"query": {"type": "string"}, "top_k": {"type": "integer"}},
                                 "required": ["query"]}, self._recall))
        self.register(AgentTool("get_relationship", "获取当前角色与玩家的关系",
                                {"type": "object", "properties": {}}, self._relationship))
        self.register(AgentTool("suggest_action", "提交行为建议（仅作参考，需经规则校验）",
                                {"type": "object", "properties": {"action": {"type": "string", "enum": sorted(ACTION_WHITELIST)}}}, self._suggest_action))
        self.register(AgentTool("create_memory_candidate", "创建一条记忆候选（由后端校验后保存）",
                                {"type": "object", "properties": {"content": {"type": "string"}, "importance": {"type": "integer", "minimum": 1, "maximum": 10}},
                                 "required": ["content"]}, self._memory_candidate))

    @staticmethod
    def _npc(ctx: ToolContext):
        return ctx.engine.npcs.get(ctx.npc_id)

    def _current_time(self, ctx: ToolContext, _args: dict) -> dict:
        w = ctx.engine.world
        return {"day": w.day, "time": fmt_hm(w.minute), "period": period_label(period_of(w.minute // 60))}

    def _weather(self, ctx: ToolContext, _args: dict) -> dict:
        w = ctx.engine.world
        return {"weather": w.weather, "label": weather_label(w.weather)}

    def _location(self, ctx: ToolContext, _args: dict) -> dict:
        npc = self._npc(ctx)
        if npc is None:
            return {}
        scene = ctx.engine.graph.scenes.get(npc.scene_id, {})
        spot = ctx.engine.graph.spot(npc.target_id) if npc.target_id else None
        return {"scene_id": npc.scene_id, "scene_name": scene.get("name", npc.scene_id),
                "spot": spot["name"] if spot else "", "action": action_label(npc.action)}

    def _nearby(self, ctx: ToolContext, _args: dict) -> list[dict]:
        npc = self._npc(ctx)
        if npc is None:
            return []
        out = []
        for other in ctx.engine.npcs.values():
            if other.npc_id == npc.npc_id or other.scene_id != npc.scene_id:
                continue
            out.append({"id": other.npc_id, "name": ctx.engine.characters[other.npc_id]["name"],
                        "action": action_label(other.action)})
        return out

    def _events(self, ctx: ToolContext, _args: dict) -> list[dict]:
        active = ctx.engine.event_system.public_active(ctx.engine.world)
        return [{"id": active["event_id"], "name": active["name"], "announcement": active["announcement"]}] if active else []

    def _recall(self, ctx: ToolContext, args: dict) -> list[dict]:
        query = str(args.get("query", ""))[:120]
        top_k = min(5, max(1, int(args.get("top_k", 5) or 5)))
        key = ("recall", query, top_k)
        if key in ctx.cache:
            return ctx.cache[key]
        import asyncio
        if ctx.db is not None:
            # 由上层在事件循环中预取；这里返回缓存结果（同步接口）
            return ctx.cache.get(("memories",), [])
        return []

    def _relationship(self, ctx: ToolContext, _args: dict) -> dict:
        return ctx.cache.get(("relationship",), {})

    def _suggest_action(self, ctx: ToolContext, args: dict) -> dict:
        action = str(args.get("action", ""))
        if action not in ACTION_WHITELIST:
            return {"accepted": False, "reason": "action_not_allowed"}
        return {"accepted": True, "action": action, "note": "仅作为建议，实际行为由规则决策"}

    def _memory_candidate(self, ctx: ToolContext, args: dict) -> dict:
        content = str(args.get("content", ""))[:120]
        return {"accepted": bool(content), "content": content, "importance": int(args.get("importance", 5) or 5)}


tool_registry = ToolRegistry()
