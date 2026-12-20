"""环境感知：把权威世界状态裁剪为某个 NPC 可以知道的局部信息。"""
from __future__ import annotations

from app.simulation.time_system import action_label, fmt_hm, period_label, period_of, weather_label

EMOTION_LABELS = {
    "neutral": "平静", "happy": "开心", "sad": "难过", "angry": "生气", "tired": "疲惫",
    "excited": "兴奋", "calm": "从容", "curious": "好奇", "focused": "专注", "confident": "自信",
    "relaxed": "放松", "sleepy": "困倦", "stressed": "压力大", "hungry": "饿了", "confused": "困惑",
    "aloof": "高冷",
}


def emotion_label(emotion: str) -> str:
    return EMOTION_LABELS.get(emotion, emotion)


def perceive(engine, npc_id: str) -> dict:
    w = engine.world
    npc = engine.npcs[npc_id]
    char = engine.characters[npc_id]
    scene = engine.graph.scenes.get(npc.scene_id, {})
    spot = engine.graph.spot(npc.target_id) if npc.target_id else None
    nearby = []
    for other in engine.npcs.values():
        if other.npc_id == npc_id or other.scene_id != npc.scene_id:
            continue
        nearby.append({"id": other.npc_id, "name": engine.characters[other.npc_id]["name"],
                       "action": action_label(other.action), "emotion": emotion_label(other.emotion),
                       "distance": round(((other.x - npc.x) ** 2 + (other.y - npc.y) ** 2) ** 0.5, 1)})
    active = engine.event_system.public_active(w)
    return {
        "day": w.day, "time": fmt_hm(w.minute), "period": period_label(period_of(w.minute // 60)),
        "weather": w.weather, "weather_label": weather_label(w.weather),
        "scene_id": npc.scene_id, "scene_name": scene.get("name", npc.scene_id),
        "spot_id": npc.target_id, "spot_name": spot["name"] if spot else "",
        "action": npc.action, "action_label": action_label(npc.action),
        "emotion": npc.emotion, "emotion_label": emotion_label(npc.emotion),
        "energy": npc.energy, "hunger": npc.hunger, "stress": npc.stress, "happiness": npc.happiness,
        "nearby_npcs": nearby,
        "active_event": ({"id": active["event_id"], "name": active["name"], "announcement": active["announcement"]}
                         if active else None),
        "character": {"id": npc_id, "name": char["name"], "occupation": char.get("occupation", "")},
    }


def world_context_text(perception: dict) -> str:
    lines = [
        f"第{perception['day']}天 {perception['time']}（{perception['period']}），天气：{perception['weather_label']}。",
        f"你目前在「{perception['scene_name']}」的「{perception['spot_name'] or '过道'}」，正在{perception['action_label']}。",
        f"你的状态：精力 {int(perception['energy'])}/100，饥饿 {int(perception['hunger'])}/100，压力 {int(perception['stress'])}/100，心情 {perception['emotion_label']}。",
    ]
    if perception["nearby_npcs"]:
        names = "、".join(f"{n['name']}（{n['action']}）" for n in perception["nearby_npcs"][:4])
        lines.append(f"附近的人：{names}。")
    ev = perception.get("active_event")
    if ev:
        lines.append(f"当前公共事件：{ev['name']}——{ev['announcement']}")
    return "\n".join(lines)
