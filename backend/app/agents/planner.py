"""行为规划：第一版以规则效用决策为主，LLM 仅作为可选的复杂情境建议来源。

任何 LLM 建议都必须经过白名单与条件校验，不能直接修改公共世界。
"""
from __future__ import annotations

from app.agents.tools import ACTION_WHITELIST
from app.simulation.npc_system import ACTION_SPOTS


class RulePlanner:
    """与 NPCSystem.decide 保持一致的高层规则说明，用于观察器展示与校验。"""

    def explain(self, npc, character: dict, active_event: dict | None) -> str:
        if active_event and npc.npc_id in (active_event.get("reactions") or {}):
            return f"公共事件「{active_event['name']}」优先，需要立即响应。"
        if npc.action == "move_to":
            return npc.reason or "正在前往目的地。"
        if npc.action != "idle":
            return npc.reason or f"正在{character.get('occupation', '生活')}。"
        return npc.reason or "等待下一步安排。"


def validate_llm_plan(suggestion: dict, character: dict) -> dict | None:
    """校验模型给出的行为建议：必须是白名单动作，且有可用地点。"""
    if not isinstance(suggestion, dict):
        return None
    action = suggestion.get("action")
    if action not in ACTION_WHITELIST:
        return None
    spot = suggestion.get("spot_id")
    valid_spots = ACTION_SPOTS.get(action, [])
    if spot and spot not in valid_spots and spot not in ACTION_SPOTS["free_time"]:
        spot = None
    return {"action": action, "spot_id": spot, "reason": str(suggestion.get("reason", ""))[:80]}


rule_planner = RulePlanner()
