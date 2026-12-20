"""校验后端数据配置：角色日程地点、事件条件、对话库、布局连通性。"""
from __future__ import annotations

import sys
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
BACKEND = ROOT / "backend"
sys.path.insert(0, str(ROOT / "tools" / "art"))
import layout  # noqa: E402

VALID_ACTIONS = {
    "idle", "walk", "move_to", "work", "sit", "eat", "drink_coffee", "rest", "talk", "read", "use_computer",
    "play_music", "observe", "sleep", "wake_up", "free_time", "charge", "meeting", "attend_meeting",
    "repair_coffee", "inspect_server", "inspect_robot", "turn_on_emergency_light", "find_charging_station",
    "find_shelter", "observe_rain", "watch_show", "search_cat", "hide", "promote_coffee", "patrol",
}
VALID_WEATHER = {"clear", "cloudy", "light_rain", "heavy_rain"}


def main() -> int:
    errors: list[str] = []
    loc = yaml.safe_load((BACKEND / "data" / "locations" / "locations.yaml").read_text(encoding="utf-8"))
    scenes = loc["scenes"]
    all_spots = {}
    for sid, sc in scenes.items():
        for sp_id, sp in sc["spots"].items():
            all_spots[sp_id] = sid
        for d in sc["doors"]:
            if d.get("target_scene"):
                if d["target_scene"] not in scenes:
                    errors.append(f"{sid} 的门 {d['id']} 指向不存在的场景 {d['target_scene']}")
                elif d["target_spot"] not in scenes[d["target_scene"]]["spots"]:
                    errors.append(f"{sid} 的门 {d['id']} 目标点不存在 {d['target_spot']}")
    chars = []
    for p in sorted((BACKEND / "data" / "characters").glob("*.yaml")):
        ch = yaml.safe_load(p.read_text(encoding="utf-8"))
        chars.append(ch["id"])
        for key in ("id", "name", "occupation", "personality", "traits", "likes", "goals", "speech", "initial_state", "schedule", "mock"):
            if key not in ch:
                errors.append(f"{p.name} 缺少字段 {key}")
        for entry in ch.get("schedule", []):
            if entry["action"] not in VALID_ACTIONS:
                errors.append(f"{ch['id']} 日程动作未定义: {entry['action']}")
            if entry["location"] not in all_spots:
                errors.append(f"{ch['id']} 日程地点不存在: {entry['location']}")
        for attr, val in ch.get("initial_state", {}).items():
            if attr in ("energy", "hunger", "stress", "happiness", "social_need") and not (0 <= val <= 100):
                errors.append(f"{ch['id']} 初始属性越界: {attr}={val}")
    if len(chars) < 7:
        errors.append(f"角色数量不足: {len(chars)}")
    # 事件
    events = []
    for p in sorted((BACKEND / "data" / "events").glob("*.yaml")):
        ev = yaml.safe_load(p.read_text(encoding="utf-8"))
        events.append(ev["id"])
        for key in ("id", "name", "duration_minutes", "cooldown_days", "conditions", "effects", "npc_reactions", "announcement"):
            if key not in ev:
                errors.append(f"{p.name} 缺少字段 {key}")
        for npc_id, reaction in (ev.get("npc_reactions") or {}).items():
            if npc_id not in chars:
                errors.append(f"事件 {ev['id']} 引用了不存在的角色 {npc_id}")
            if reaction not in VALID_ACTIONS:
                errors.append(f"事件 {ev['id']} 的反应动作未定义: {reaction}")
        for w in (ev.get("conditions") or {}).get("weather", []):
            if w not in VALID_WEATHER:
                errors.append(f"事件 {ev['id']} 天气条件非法: {w}")
    if len(events) < 8:
        errors.append(f"事件数量不足: {len(events)}")
    # 社交对话库
    social = yaml.safe_load((BACKEND / "data" / "dialogue_fallback" / "social.yaml").read_text(encoding="utf-8"))
    for dlg in social["dialogues"]:
        if dlg["scene"] not in scenes:
            errors.append(f"社交对话场景不存在: {dlg['scene']}")
        for pid in dlg["participants"]:
            if pid not in chars:
                errors.append(f"社交对话角色不存在: {pid}")
        for speaker, _text in dlg["lines"]:
            if speaker not in dlg["participants"]:
                errors.append(f"社交对话发言者不在参与者中: {speaker}")
    # 布局连通性
    report = layout.check_connectivity(layout.build_all())
    for sid, rep in report.items():
        if rep["unreachable"]:
            errors.append(f"场景 {sid} 存在不可达地点: {rep['unreachable']}")
    # 小镇布局 JSON 与布局一致
    import json
    gdoc = json.loads((ROOT / "helloagents-ai-town" / "data" / "town_layout.json").read_text(encoding="utf-8"))
    for sid in scenes:
        if sid not in gdoc["scenes"]:
            errors.append(f"town_layout.json 缺少场景 {sid}")
    print(f"validate_data: {len(chars)} characters, {len(events)} events, {len(social['dialogues'])} social dialogues, {len(errors)} errors")
    for e in errors:
        print("  ERROR:", e)
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
