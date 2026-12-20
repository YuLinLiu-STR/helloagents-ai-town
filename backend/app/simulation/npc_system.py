"""NPC 自主行为系统：三层架构（状态机 / 规则效用决策 / 可选 LLM 建议）。

后端维护权威逻辑位置与动作，客户端只负责插值、动画与气泡表现。
"""
from __future__ import annotations

import json
import math
import random
import time
from dataclasses import dataclass, field
from datetime import datetime, timezone

from app.simulation.location_graph import LocationGraph
from app.simulation.time_system import abs_minute, action_label, fmt_hm, parse_hm

# 各动作默认持续时间（游戏分钟）
ACTION_DURATIONS = {
    "work": 60, "use_computer": 45, "meeting": 30, "attend_meeting": 30, "eat": 20,
    "drink_coffee": 10, "rest": 25, "read": 30, "free_time": 30, "play_music": 45,
    "watch_show": 30, "observe_rain": 20, "charge": 40, "patrol": 25, "repair_coffee": 25,
    "inspect_server": 20, "inspect_robot": 15, "turn_on_emergency_light": 15,
    "find_charging_station": 25, "find_shelter": 20, "search_cat": 25, "hide": 25,
    "promote_coffee": 25, "observe": 15, "sit": 20, "wake_up": 10, "talk": 4,
}

# 动作 -> 候选地点（按偏好顺序；同场景优先）
ACTION_SPOTS: dict[str, list[str]] = {
    "eat": ["table_cafe_01", "table_cafe_02", "table_cafe_03", "table_cafe_04", "table_bar_01", "table_bar_02", "kitchen"],
    "drink_coffee": ["counter_01", "coffee_machine_01", "coffee_pickup", "bar_counter", "kitchen"],
    "rest": ["sofa_office_01", "sofa_office_02", "sofa_apartment", "cat_bed", "cafe_window"],
    "sleep": ["sleep_apartment", "cat_bed"],
    "charge": ["server_rack"],
    "read": ["desk_apartment", "cafe_window", "sofa_apartment"],
    "meeting": ["meeting_01", "meeting_02", "meeting_03"],
    "attend_meeting": ["meeting_01", "meeting_02", "meeting_03"],
    "work": ["desk_zero", "desk_rain", "desk_chen", "desk_research", "summer_work", "stage_01", "bartender_work"],
    "use_computer": ["desk_zero", "desk_rain", "desk_chen", "desk_research"],
    "play_music": ["stage_01"],
    "watch_show": ["table_bar_01", "table_bar_02", "bar_center"],
    "observe_rain": ["cafe_window", "cafe_exit"],
    "inspect_server": ["server_rack"],
    "repair_coffee": ["coffee_machine_01", "summer_work"],
    "turn_on_emergency_light": ["attendance"],
    "find_charging_station": ["server_rack"],
    "find_shelter": ["cafe_window", "bar_center", "sofa_apartment", "cafe_exit"],
    "search_cat": ["oldtown_plaza", "plaza_center", "boardwalk_02"],
    "hide": ["cat_bed"],
    "promote_coffee": ["summer_work", "counter_01"],
    "inspect_robot": ["water_cooler", "coffee_pickup"],
    "observe": ["plaza_center", "boardwalk_01"],
    "patrol": ["plaza_center", "north_street_01", "main_street_01", "oldtown_plaza"],
    "free_time": ["plaza_bench_01", "plaza_bench_02", "plaza_center", "cafe_window", "boardwalk_01",
                  "boardwalk_02", "oldtown_plaza", "main_street_01", "bar_center", "north_street_01", "cat_bed"],
    "sit": ["plaza_bench_01", "plaza_bench_02", "table_cafe_01", "table_cafe_02"],
}

# 角色特化的地点偏好
CHARACTER_SPOT_PREFS: dict[str, dict[str, list[str]]] = {
    "zero": {"sleep": ["sleep_zero"], "rest": ["sofa_office_01", "sofa_office_02", "sofa_apartment"], "drink_coffee": ["coffee_machine_01", "counter_01"]},
    "rain": {"sleep": ["sleep_rain"], "rest": ["cafe_window", "sofa_apartment", "sofa_office_01"], "free_time": ["cafe_window", "plaza_bench_02", "boardwalk_01"]},
    "chen": {"sleep": ["sleep_chen"], "rest": ["sofa_office_02", "sofa_office_01"], "free_time": ["main_street_01", "plaza_center", "bar_counter"]},
    "summer": {"sleep": ["sleep_summer"], "rest": ["cafe_window", "sofa_apartment"], "eat": ["table_cafe_04", "table_cafe_03", "kitchen"], "free_time": ["cafe_front", "plaza_center", "bar_counter"]},
    "m07": {"sleep": ["sleep_m07"], "rest": ["sofa_office_01", "cat_bed"], "charge": ["server_rack"], "free_time": ["plaza_center", "bar_center", "cafe_window"]},
    "echo": {"sleep": ["sleep_echo"], "eat": ["table_cafe_04", "table_cafe_03", "table_bar_02"], "free_time": ["boardwalk_01", "oldtown_plaza", "boardwalk_02"]},
    "pixel": {"sleep": ["cat_bed"], "rest": ["cat_bed", "cafe_window"], "free_time": ["plaza_center", "plaza_bench_01", "boardwalk_02", "oldtown_plaza", "cat_bed"]},
}


@dataclass
class NpcRuntime:
    npc_id: str
    scene_id: str
    x: float
    y: float
    target_x: float = 0.0
    target_y: float = 0.0
    action: str = "idle"
    target_id: str | None = None
    pending_action: str | None = None
    pending_target_id: str | None = None
    emotion: str = "neutral"
    goal: str = ""
    reason: str = ""
    decision_source: str = "rule"
    energy: float = 70.0
    hunger: float = 30.0
    stress: float = 30.0
    happiness: float = 65.0
    social_need: float = 40.0
    money: float = 1000.0
    action_remaining: int = 0
    action_started_minute: int = 0
    route: list[dict] = field(default_factory=list)
    leg_index: int = 0
    point_index: int = 0
    schedule_index: int = -1
    today_action_count: int = 0
    count_day: int = 1
    social_cooldown_until: int = 0
    facing: str = "down"
    speech: str = ""
    speech_until: float = 0.0
    # 运行时非持久化字段
    path: list = field(default_factory=list)

    def to_row_dict(self) -> dict:
        return {
            "npc_id": self.npc_id, "scene_id": self.scene_id, "x": self.x, "y": self.y,
            "target_x": self.target_x, "target_y": self.target_y, "action": self.action,
            "target_id": self.target_id, "pending_action": self.pending_action,
            "pending_target_id": self.pending_target_id, "emotion": self.emotion, "goal": self.goal,
            "reason": self.reason, "decision_source": self.decision_source, "energy": self.energy,
            "hunger": self.hunger, "stress": self.stress, "happiness": self.happiness,
            "social_need": self.social_need, "money": self.money, "action_remaining": self.action_remaining,
            "action_started_minute": self.action_started_minute,
            "path": json.dumps(self.route, ensure_ascii=False),
            "schedule_index": self.schedule_index, "today_action_count": self.today_action_count,
            "count_day": self.count_day, "social_cooldown_until": self.social_cooldown_until,
        }

    @classmethod
    def from_row(cls, row) -> "NpcRuntime":
        try:
            route = json.loads(row.path or "[]")
        except Exception:
            route = []
        rt = cls(
            npc_id=row.npc_id, scene_id=row.scene_id, x=row.x, y=row.y, target_x=row.target_x, target_y=row.target_y,
            action=row.action, target_id=row.target_id, pending_action=row.pending_action,
            pending_target_id=row.pending_target_id, emotion=row.emotion, goal=row.goal, reason=row.reason,
            decision_source=row.decision_source, energy=row.energy, hunger=row.hunger, stress=row.stress,
            happiness=row.happiness, social_need=row.social_need, money=row.money,
            action_remaining=row.action_remaining, action_started_minute=row.action_started_minute,
            schedule_index=row.schedule_index, today_action_count=row.today_action_count,
            count_day=row.count_day, social_cooldown_until=row.social_cooldown_until,
        )
        if route and isinstance(route, list):
            rt.route = route
            # 如果持久化时仍在移动，将 pending 恢复为当前移动状态
            if rt.action == "move_to" and rt.pending_action:
                rt.action = "move_to"
            else:
                rt.route = []
        return rt


def parse_schedule(character: dict) -> list[dict]:
    entries = []
    for e in character.get("schedule", []):
        entries.append({"minute": parse_hm(e["time"]), "time": e["time"], "action": e["action"], "location": e["location"]})
    entries.sort(key=lambda x: x["minute"])
    return entries


def schedule_at(entries: list[dict], minute: int) -> tuple[int, dict | None]:
    """返回当前分钟应执行的日程条目下标（当天最后一条已过时间的日程）。"""
    idx = -1
    for i, e in enumerate(entries):
        if e["minute"] <= minute:
            idx = i
        else:
            break
    if idx == -1 and entries:
        idx = len(entries) - 1  # 凌晨未到第一条时沿用最后一条（前一天延续）
    return idx, (entries[idx] if entries else None)


def minutes_until_next(entries: list[dict], idx: int, minute: int) -> int:
    if not entries:
        return 30
    nxt = entries[(idx + 1) % len(entries)]
    delta = (nxt["minute"] - minute) % 1440
    if delta == 0:
        delta = 1440
    return delta


class NPCSystem:
    def __init__(self, graph: LocationGraph, characters: dict[str, dict], rng: random.Random | None = None):
        self.graph = graph
        self.characters = characters
        self.rng = rng or random.Random(20260101)
        self.schedules: dict[str, list[dict]] = {cid: parse_schedule(ch) for cid, ch in characters.items()}
        self._town_entrance: dict[str, str] = {}
        self._build_entrance_map()

    # ------------------------------------------------------------------
    def _build_entrance_map(self) -> None:
        town = self.graph.scenes["town"]
        door_spots = [(sid, sp) for sid, sp in town["spots"].items() if "door" in sp.get("tags", [])]
        for d in town.get("doors", []):
            if not d.get("target_scene"):
                continue
            dx, dy = d["pos"]
            best, best_dist = None, 1e18
            for sid, sp in door_spots:
                dist = (sp["pos"][0] - dx) ** 2 + (sp["pos"][1] - dy) ** 2
                if dist < best_dist:
                    best, best_dist = sid, dist
            if best:
                self._town_entrance[d["target_scene"]] = best

    def exit_spot(self, scene_id: str) -> str | None:
        for sid, sp in self.graph.scenes[scene_id]["spots"].items():
            if "exit" in sp.get("tags", []):
                return sid
        return None

    # ------------------------------------------------------------------
    def create_initial_runtime(self, world_day: int, world_minute: int) -> dict[str, NpcRuntime]:
        out: dict[str, NpcRuntime] = {}
        for cid, ch in self.characters.items():
            init = ch.get("initial_state", {})
            entries = self.schedules[cid]
            idx, entry = schedule_at(entries, world_minute)
            spot = entry["location"] if entry else None
            if not spot or not self.graph.spot(spot):
                # 兜底：角色默认位置
                spot = self._fallback_spot(cid)
            scene = self.graph.spot_scene(spot)
            x, y = self.graph.spot_pos(spot)
            rt = NpcRuntime(
                npc_id=cid, scene_id=scene, x=x, y=y, target_x=x, target_y=y,
                action=entry["action"] if entry else "free_time", target_id=spot,
                emotion=init.get("emotion", "neutral"), energy=init.get("energy", 70),
                hunger=init.get("hunger", 30), stress=init.get("stress", 30),
                happiness=init.get("happiness", 65), social_need=init.get("social_need", 40),
                money=init.get("money", 1000), schedule_index=idx,
                goal=(ch.get("goals") or [""])[0], reason="按日程开始新的一天",
                decision_source="schedule", count_day=world_day,
            )
            rt.action_remaining = min(minutes_until_next(entries, idx, world_minute), 90) if rt.action != "sleep" else minutes_until_next(entries, idx, world_minute)
            rt.action_started_minute = abs_minute(world_day, world_minute)
            out[cid] = rt
        return out

    def _fallback_spot(self, cid: str) -> str:
        ch = self.characters[cid]
        default_scene = ch.get("default_location", "town")
        if default_scene in self.graph.scenes:
            cands = self.graph.spots_with_tag(default_scene, ["wander", "work", "sit", "free_time"])
            if cands:
                return cands[0]
        return "plaza_center"

    # ------------------------------------------------------------------
    # 目标占用与地点选择
    # ------------------------------------------------------------------
    def is_spot_occupied(self, npcs: dict[str, NpcRuntime], spot_id: str, exclude_id: str) -> bool:
        for other in npcs.values():
            if other.npc_id == exclude_id:
                continue
            if other.target_id == spot_id or other.pending_target_id == spot_id:
                return True
        return False

    def choose_spot(self, npc: NpcRuntime, action: str, npcs: dict[str, NpcRuntime], preferred: str | None = None) -> str | None:
        if preferred and self.graph.spot(preferred):
            if not self.is_spot_occupied(npcs, preferred, npc.npc_id):
                return preferred
        prefs = CHARACTER_SPOT_PREFS.get(npc.npc_id, {}).get(action) or ACTION_SPOTS.get(action) or ACTION_SPOTS["free_time"]
        candidates = []
        for i, sid in enumerate(prefs):
            if not self.graph.spot(sid):
                continue
            scene = self.graph.spot_scene(sid)
            same = 0 if scene == npc.scene_id else 1
            candidates.append((same, i, sid))
        candidates.sort()
        for _same, _i, sid in candidates:
            if not self.is_spot_occupied(npcs, sid, npc.npc_id):
                return sid
        # 全部被占用：退化为任意空闲的闲逛点
        for sid in ACTION_SPOTS["free_time"]:
            if self.graph.spot(sid) and not self.is_spot_occupied(npcs, sid, npc.npc_id):
                return sid
        return None

    # ------------------------------------------------------------------
    # 路线规划
    # ------------------------------------------------------------------
    def plan_route(self, scene_id: str, start: tuple[float, float], target_spot: str) -> list[dict]:
        target_scene = self.graph.spot_scene(target_spot)
        if target_scene is None:
            return []
        legs: list[dict] = []
        if scene_id == target_scene:
            pts = self.graph.find_path(scene_id, start, target_spot)
            if not pts:
                return []
            return [{"scene": scene_id, "points": [[round(px, 1), round(py, 1)] for px, py in pts]}]

        cur_scene = scene_id
        cur_pos = start
        if cur_scene != "town":
            ex_spot = self.exit_spot(cur_scene)
            if not ex_spot:
                return []
            pts = self.graph.find_path(cur_scene, cur_pos, ex_spot)
            if not pts:
                return []
            door = self.graph.exit_door(cur_scene)
            arrive = door["target_spot"] if door else "plaza_center"
            legs.append({"scene": cur_scene, "points": [[round(px, 1), round(py, 1)] for px, py in pts],
                         "transition_to": "town", "arrive_spot": arrive})
            cur_scene = "town"
            cur_pos = self.graph.spot_pos(arrive) or self.graph.spawn("town")

        if target_scene == "town":
            pts = self.graph.find_path("town", cur_pos, target_spot)
            if not pts:
                return []
            legs.append({"scene": "town", "points": [[round(px, 1), round(py, 1)] for px, py in pts]})
            return legs

        # 从 town 前往目标建筑入口
        entrance_spot = self._town_entrance.get(target_scene)
        town_door = None
        for d in self.graph.scenes["town"].get("doors", []):
            if d.get("target_scene") == target_scene:
                town_door = d
                break
        if not entrance_spot or not town_door:
            return []
        pts = self.graph.find_path("town", cur_pos, entrance_spot)
        if not pts:
            return []
        arrive_inside = town_door["target_spot"]
        legs.append({"scene": "town", "points": [[round(px, 1), round(py, 1)] for px, py in pts],
                     "transition_to": target_scene, "arrive_spot": arrive_inside})
        inside_start = self.graph.spot_pos(arrive_inside) or self.graph.spawn(target_scene)
        pts2 = self.graph.find_path(target_scene, inside_start, target_spot)
        if not pts2:
            return []
        legs.append({"scene": target_scene, "points": [[round(px, 1), round(py, 1)] for px, py in pts2]})
        return legs

    # ------------------------------------------------------------------
    # 动作开始 / 到达 / 完成
    # ------------------------------------------------------------------
    def start_action(self, world, npc: NpcRuntime, npcs: dict[str, NpcRuntime], action: str, *, spot_id: str | None = None,
                     reason: str = "", source: str = "rule", duration: int | None = None,
                     preferred_spot: str | None = None, events: list | None = None) -> bool:
        spot = self.choose_spot(npc, action, npcs, preferred=preferred_spot or spot_id)
        if spot is None:
            self._log(world, npc, action, "failed", f"没有可用的地点，无法{action_label(action)}", events)
            npc.action = "idle"
            npc.target_id = None
            npc.pending_action = None
            npc.pending_target_id = None
            npc.route = []
            npc.reason = "找不到合适的地点"
            return False
        target_scene = self.graph.spot_scene(spot)
        tx, ty = self.graph.spot_pos(spot)
        # 计算时长
        if duration is None:
            entries = self.schedules[npc.npc_id]
            idx, _entry = schedule_at(entries, world.minute)
            if action == "sleep":
                duration = max(30, minutes_until_next(entries, idx, world.minute))
            elif action in ("work", "meeting", "read", "attend_meeting", "use_computer"):
                duration = max(10, min(ACTION_DURATIONS.get(action, 30), minutes_until_next(entries, idx, world.minute)))
            else:
                duration = ACTION_DURATIONS.get(action, 15)

        route = self.plan_route(npc.scene_id, (npc.x, npc.y), spot)
        if not route:
            self._log(world, npc, action, "failed", f"寻路失败：无法到达{self.graph.spot(spot)['name']}", events)
            npc.action = "idle"
            npc.target_id = None
            npc.pending_action = None
            npc.pending_target_id = None
            npc.route = []
            npc.reason = "寻路失败，原地等待"
            return False

        npc.pending_action = action
        npc.pending_target_id = spot
        npc.target_id = spot
        npc.target_x, npc.target_y = tx, ty
        npc.route = route
        npc.leg_index = 0
        npc.point_index = 0
        npc.reason = reason
        npc.decision_source = source
        npc._pending_duration = duration  # type: ignore[attr-defined]

        # 已经在目标点附近：直接进入动作
        if npc.scene_id == target_scene and math.hypot(npc.x - tx, npc.y - ty) < 10:
            self._arrive(world, npc, events)
            return True

        npc.action = "move_to"
        self._log(world, npc, "move_to", "started",
                  f"{reason + '，' if reason else ''}前往{self.graph.spot(spot)['name']}", events)
        self._broadcast_action(world, npc, events)
        return True

    def _arrive(self, world, npc: NpcRuntime, events: list | None) -> None:
        action = npc.pending_action or "idle"
        spot = npc.pending_target_id or npc.target_id
        duration = getattr(npc, "_pending_duration", ACTION_DURATIONS.get(action, 15))
        npc.action = action
        npc.target_id = spot
        npc.pending_action = None
        npc.pending_target_id = None
        npc.route = []
        if action == "sleep":
            # 睡眠时长以到达时间为准：一觉睡到下一次日程切换
            entries = self.schedules[npc.npc_id]
            s_idx, _entry = schedule_at(entries, world.minute)
            duration = max(30, minutes_until_next(entries, s_idx, world.minute))
        npc.action_remaining = int(duration)
        npc.action_started_minute = abs_minute(world.day, world.minute)
        if spot:
            pos = self.graph.spot_pos(spot)
            if pos:
                npc.x, npc.y = pos
                npc.target_x, npc.target_y = pos
        npc.today_action_count += 1
        world.actions_today += 1
        spot_name = self.graph.spot(spot)["name"] if spot and self.graph.spot(spot) else "附近"
        self._log(world, npc, action, "started", f"在{spot_name}{action_label(action)}", events)
        self._set_emotion_for_action(npc, action, events)
        self._broadcast_action(world, npc, events)

    def _complete_action(self, world, npc: NpcRuntime, events: list | None, memory_cb=None) -> None:
        action = npc.action
        spot = npc.target_id
        spot_name = self.graph.spot(spot)["name"] if spot and self.graph.spot(spot) else ""
        # 状态效果
        if action == "eat":
            npc.hunger -= 45
            npc.happiness += 4
        elif action == "drink_coffee":
            npc.energy += 8
            npc.stress -= 6
            npc.happiness += 2
        elif action == "rest":
            npc.energy += 12
            npc.stress -= 10
        elif action == "sleep":
            npc.energy += 10
            npc.stress -= 8
        elif action == "charge":
            npc.energy += 25
            npc.stress -= 5
        elif action in ("work", "use_computer", "meeting", "attend_meeting"):
            npc.stress += 3
            npc.happiness -= 1
        elif action in ("free_time", "play_music", "watch_show"):
            npc.happiness += 5
            npc.stress -= 5
        elif action == "read":
            npc.happiness += 3
            npc.stress -= 4
        self._clamp_needs(npc)
        self._log(world, npc, action, "completed", f"完成{action_label(action)}" + (f"（{spot_name}）" if spot_name else ""), events)
        if memory_cb and action not in ("idle", "move_to", "talk"):
            memory_cb(npc, action, spot_name)
        npc.action = "idle"
        npc.target_id = None
        npc.action_remaining = 0
        self._broadcast_action(world, npc, events)

    # ------------------------------------------------------------------
    # 需求与情绪
    # ------------------------------------------------------------------
    @staticmethod
    def _clamp_needs(npc: NpcRuntime) -> None:
        for attr in ("energy", "hunger", "stress", "happiness", "social_need"):
            setattr(npc, attr, round(max(0.0, min(100.0, getattr(npc, attr))), 2))

    def _update_needs(self, npc: NpcRuntime, minutes: int, char: dict) -> None:
        is_robot = bool(char.get("is_robot"))
        m = minutes
        act = npc.action
        if act == "sleep":
            npc.energy += 0.32 * m
            npc.stress -= 0.12 * m
            npc.hunger += 0.02 * m
        elif act == "rest":
            npc.energy += 0.22 * m
            npc.stress -= 0.20 * m
            npc.hunger += 0.02 * m
        elif act == "charge":
            npc.energy += 0.8 * m
            npc.stress -= 0.08 * m
        else:
            drain = 0.035
            if act in ("work", "meeting", "attend_meeting", "use_computer", "move_to"):
                drain = 0.05
                npc.stress += 0.03 * m
            elif act in ("free_time", "play_music", "watch_show", "read"):
                npc.stress -= 0.03 * m
            elif act == "eat":
                npc.hunger -= 1.2 * m
            elif act == "drink_coffee":
                npc.stress -= 0.1 * m
            elif act == "talk":
                npc.social_need -= 0.8 * m
                npc.happiness += 0.1 * m
            npc.energy -= drain * m
            if not is_robot:
                npc.hunger += 0.045 * m
            npc.social_need += 0.03 * m
        if npc.hunger > 75:
            npc.happiness -= 0.02 * m
        if npc.energy < 20:
            npc.happiness -= 0.02 * m
        self._clamp_needs(npc)

    def _derive_emotion(self, npc: NpcRuntime, char: dict) -> str:
        if npc.action == "sleep":
            return "sleepy"
        if npc.action == "talk":
            return "happy"
        if npc.action == "play_music":
            return "excited"
        if npc.energy < 25:
            return "tired"
        if npc.stress > 75:
            return "stressed"
        if npc.hunger > 75 and not char.get("is_robot"):
            return "hungry"
        if npc.action == "work" and npc.stress > 55:
            return "focused"
        if npc.happiness >= 78:
            return "happy"
        if char.get("is_cat"):
            return "aloof"
        if char.get("is_robot"):
            return "curious"
        if npc.happiness < 40:
            return "sad"
        return "neutral"

    def _set_emotion_for_action(self, npc: NpcRuntime, action: str, events: list | None) -> None:
        mapping = {"sleep": "sleepy", "play_music": "excited", "eat": "happy", "drink_coffee": "relaxed",
                   "free_time": "calm", "talk": "happy", "work": "focused"}
        emo = mapping.get(action)
        if emo and emo != npc.emotion:
            npc.emotion = emo
            if events is not None:
                events.append({"type": "npc.emotion", "data": {"npc_id": npc.npc_id, "emotion": emo}})

    # ------------------------------------------------------------------
    # 决策
    # ------------------------------------------------------------------
    def decide(self, world, npc: NpcRuntime, npcs: dict[str, NpcRuntime], char: dict, active_event: dict | None,
               events: list | None = None) -> None:
        if npc.action != "idle":
            return
        entries = self.schedules[npc.npc_id]
        idx, entry = schedule_at(entries, world.minute)
        is_robot = bool(char.get("is_robot"))
        is_cat = bool(char.get("is_cat"))

        # 1) 紧急事件
        if active_event and npc.npc_id in (active_event.get("reactions") or {}):
            reaction = active_event["reactions"][npc.npc_id]
            self.start_action(world, npc, npcs, reaction,
                              reason=f"公共事件「{active_event['name']}」：{action_label(reaction)}",
                              source="event", events=events)
            return

        # 2) 日程切换
        if entry and npc.schedule_index != idx:
            npc.schedule_index = idx
            self.start_action(world, npc, npcs, entry["action"], preferred_spot=entry["location"],
                              reason=f"日程 {fmt_hm(entry['minute'])}：{action_label(entry['action'])}",
                              source="schedule", events=events)
            return

        # 3) 生理需求
        if npc.energy < 15:
            act = "charge" if is_robot else "rest"
            self.start_action(world, npc, npcs, act, reason="精力过低，需要" + ("充电" if is_robot else "休息"),
                              source="need", events=events)
            return
        if npc.hunger > 80 and not is_robot:
            self.start_action(world, npc, npcs, "eat", reason="肚子饿了，去吃点东西", source="need", events=events)
            return
        if npc.stress > 85 and not is_cat:
            self.start_action(world, npc, npcs, "rest", reason="压力过高，需要放松一下", source="need", events=events)
            return

        # 4) 按日程行动 / 空闲活动（起床是一次性动作，完成后进入自由活动直到下一日程）
        if entry and entry["action"] == "wake_up":
            self.start_action(world, npc, npcs, "free_time",
                              reason="已经起床，先活动一下", source="schedule", events=events)
        elif entry:
            self.start_action(world, npc, npcs, entry["action"], preferred_spot=entry["location"],
                              reason=f"继续日程：{action_label(entry['action'])}", source="schedule", events=events)
        else:
            self.start_action(world, npc, npcs, "free_time", reason="空闲时间，随便逛逛", source="rule", events=events)

    # ------------------------------------------------------------------
    # 每游戏分钟推进
    # ------------------------------------------------------------------
    def step(self, world, npcs: dict[str, NpcRuntime], active_event: dict | None, events: list,
             speed: float, memory_cb=None) -> None:
        for cid, npc in npcs.items():
            char = self.characters[cid]
            if npc.count_day != world.day:
                npc.count_day = world.day
                npc.today_action_count = 0

            self._update_needs(npc, 1, char)

            # 紧急事件 / 日程切换：中断当前动作（含移动中的动作），立即响应更高优先级
            entries = self.schedules[cid]
            idx, _entry = schedule_at(entries, world.minute)
            reaction = ((active_event.get("reactions") or {}).get(cid) if active_event else None)
            want_cancel = False
            cancel_reason = ""
            current_or_pending = npc.pending_action or npc.action
            if reaction and npc.action not in ("idle", "sleep", "talk") and current_or_pending != reaction:
                want_cancel = True
                cancel_reason = f"公共事件「{active_event['name']}」，中断{action_label(current_or_pending)}"
            elif (not reaction and npc.action not in ("idle", "sleep", "talk") and npc.schedule_index != idx):
                if not (npc.pending_action and _entry and npc.pending_action == _entry.get("action")):
                    want_cancel = True
                    cancel_reason = f"日程切换，结束{action_label(current_or_pending)}"
            if want_cancel:
                self._log(world, npc, npc.action, "cancelled", cancel_reason, events)
                npc.action = "idle"
                npc.target_id = None
                npc.pending_action = None
                npc.pending_target_id = None
                npc.route = []
                npc.action_remaining = 0
                self._broadcast_action(world, npc, events)

            if npc.action == "move_to":
                self._advance_movement(world, npc, npcs, speed, events)
            elif npc.action == "talk":
                npc.action_remaining -= 1
                if npc.action_remaining <= 0:
                    npc.action = "idle"
                    npc.target_id = None
                    self._broadcast_action(world, npc, events)
            elif npc.action != "idle":
                npc.action_remaining -= 1
                if npc.action_remaining <= 0:
                    self._complete_action(world, npc, events, memory_cb=memory_cb)

            # 决策（空闲时）
            self.decide(world, npc, npcs, char, active_event, events)

            # 情绪派生
            emo = self._derive_emotion(npc, char)
            if emo != npc.emotion:
                npc.emotion = emo
                events.append({"type": "npc.emotion", "data": {"npc_id": cid, "emotion": emo}})

    def _advance_movement(self, world, npc: NpcRuntime, npcs: dict[str, NpcRuntime], speed: float, events: list) -> None:
        budget = speed
        guard = 0
        while budget > 0 and npc.action == "move_to" and guard < 64:
            guard += 1
            if not npc.route or npc.leg_index >= len(npc.route):
                # 路线异常：重新规划或失败
                self._fail_movement(world, npc, npcs, events)
                return
            leg = npc.route[npc.leg_index]
            pts = leg["points"]
            if npc.point_index >= len(pts):
                # 本段结束
                if self._finish_leg(world, npc, npcs, events):
                    continue
                else:
                    return
            tx, ty = pts[npc.point_index]
            dx, dy = tx - npc.x, ty - npc.y
            dist = math.hypot(dx, dy)
            if dist <= budget:
                npc.x, npc.y = tx, ty
                budget -= dist
                npc.point_index += 1
                self._update_facing(npc, dx, dy)
                if npc.point_index >= len(pts):
                    if not self._finish_leg(world, npc, npcs, events):
                        return
            else:
                npc.x += dx / dist * budget
                npc.y += dy / dist * budget
                self._update_facing(npc, dx, dy)
                budget = 0
        if npc.action == "move_to":
            npc.target_x, npc.target_y = npc.route[npc.leg_index]["points"][-1]

    def _finish_leg(self, world, npc: NpcRuntime, npcs: dict[str, NpcRuntime], events: list) -> bool:
        """完成一段路线；返回 True 表示继续下一段，False 表示已到达或失败。"""
        leg = npc.route[npc.leg_index]
        transition = leg.get("transition_to")
        if transition:
            arrive_spot = leg.get("arrive_spot")
            pos = self.graph.spot_pos(arrive_spot) if arrive_spot else None
            if pos is None:
                pos = self.graph.spawn(transition)
            old_scene = npc.scene_id
            npc.scene_id = transition
            npc.x, npc.y = pos
            npc.leg_index += 1
            npc.point_index = 0
            if npc.leg_index >= len(npc.route):
                self._arrive(world, npc, events)
                return False
            events.append({"type": "npc.action", "data": {
                "npc_id": npc.npc_id, "action": "move_to", "action_label": action_label("move_to"),
                "target_id": npc.pending_target_id, "scene_id": npc.scene_id,
                "emotion": npc.emotion, "reason": npc.reason, "source": npc.decision_source,
                "from_scene": old_scene,
            }})
            return True
        npc.leg_index += 1
        npc.point_index = 0
        if npc.leg_index >= len(npc.route):
            self._arrive(world, npc, events)
            return False
        return True

    def _fail_movement(self, world, npc: NpcRuntime, npcs: dict[str, NpcRuntime], events: list) -> None:
        self._log(world, npc, "move_to", "failed", "移动路线异常，重新规划", events)
        npc.action = "idle"
        npc.pending_action = None
        npc.pending_target_id = None
        npc.target_id = None
        npc.route = []
        npc.reason = "移动失败，原地等待"

    @staticmethod
    def _update_facing(npc: NpcRuntime, dx: float, dy: float) -> None:
        if abs(dx) > abs(dy):
            npc.facing = "right" if dx > 0 else "left"
        elif abs(dy) > 0.01:
            npc.facing = "down" if dy > 0 else "up"

    # ------------------------------------------------------------------
    # 广播与日志
    # ------------------------------------------------------------------
    def _broadcast_action(self, world, npc: NpcRuntime, events: list | None) -> None:
        if events is None:
            return
        events.append({"type": "npc.action", "data": {
            "npc_id": npc.npc_id, "action": npc.action, "action_label": action_label(npc.action),
            "target_id": npc.target_id, "scene_id": npc.scene_id, "emotion": npc.emotion,
            "reason": npc.reason, "source": npc.decision_source,
            "position": {"x": round(npc.x, 1), "y": round(npc.y, 1)},
        }})

    def _log(self, world, npc: NpcRuntime, action: str, status: str, summary: str, events: list | None) -> None:
        if events is None:
            return
        events.append({"type": "_log", "data": {
            "npc_id": npc.npc_id, "action": action, "scene_id": npc.scene_id, "target_id": npc.target_id,
            "status": status, "summary": summary[:190], "emotion": npc.emotion, "speech": "",
            "game_day": world.day, "game_minute": world.minute,
        }})

    def set_speech(self, npc: NpcRuntime, text: str, duration_sec: float = 4.5) -> None:
        npc.speech = text
        npc.speech_until = time.monotonic() + duration_sec
