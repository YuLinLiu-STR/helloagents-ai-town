"""API 响应组装辅助：角色、状态、观察器数据。"""
from __future__ import annotations

from app.database import repositories as repo
from app.memory.memory_manager import memory_manager
from app.memory.retrieval import parse_tags
from app.simulation.relationship_system import level_of, to_out
from app.simulation.time_system import action_label, fmt_hm


def npc_profile(ch: dict) -> dict:
    return {
        "id": ch["id"], "name": ch["name"], "english_name": ch.get("english_name", ch["name"]),
        "age": ch.get("age", 0), "occupation": ch.get("occupation", ""),
        "theme_color": ch.get("appearance", {}).get("theme_color", "#00F5FF"),
        "traits": ch.get("traits", []), "likes": ch.get("likes", []), "dislikes": ch.get("dislikes", []),
        "goals": ch.get("goals", []), "speech_style": ch.get("speech", {}).get("style", ""),
        "is_robot": bool(ch.get("is_robot")), "is_cat": bool(ch.get("is_cat")),
        "home": ch.get("home", ""), "workplace": ch.get("workplace", ""),
        "greeting": ch.get("speech", {}).get("greeting", ""),
    }


def npc_state(engine, npc) -> dict:
    scene = engine.graph.scenes.get(npc.scene_id, {})
    return {
        "scene_id": npc.scene_id, "scene_name": scene.get("name", npc.scene_id),
        "position": {"x": round(npc.x, 1), "y": round(npc.y, 1)},
        "action": npc.action, "action_label": action_label(npc.action), "target_id": npc.target_id,
        "emotion": npc.emotion, "goal": npc.goal, "reason": npc.reason,
        "decision_source": npc.decision_source,
        "energy": round(npc.energy, 1), "hunger": round(npc.hunger, 1), "stress": round(npc.stress, 1),
        "happiness": round(npc.happiness, 1), "social_need": round(npc.social_need, 1),
        "money": round(npc.money, 1),
    }


def memory_out(m) -> dict:
    return {
        "id": m.id, "scope": m.scope, "npc_id": m.npc_id, "memory_type": m.memory_type,
        "content": m.content, "importance": m.importance, "emotion": m.emotion,
        "tags": parse_tags(m.tags), "game_day": m.game_day,
        "created_at": m.created_at.isoformat() if m.created_at else "",
    }


def action_log_out(row) -> dict:
    status_label = {"started": "进行", "completed": "完成", "failed": "失败", "cancelled": "中断"}.get(row.status, row.status)
    return {
        "time": f"第{row.game_day}天 {fmt_hm(row.game_minute)}", "action": row.action,
        "label": action_label(row.action), "status": row.status, "status_label": status_label,
        "summary": row.summary, "scene_id": row.scene_id,
    }


async def memories_for(engine, db, npc_id: str, session_id: str | None, limit: int = 15) -> dict:
    public = await memory_manager.list_public(db, npc_id, limit=limit)
    private = []
    if session_id:
        private = await repo.list_memories(db, scope="private", session_id=session_id, npc_id=npc_id, limit=limit)
    return {
        "npc_id": npc_id,
        "public": [memory_out(m) for m in public],
        "private": [memory_out(m) for m in private],
    }


async def build_inspector(engine, db, npc_id: str, session_id: str | None) -> dict:
    ch = engine.characters[npc_id]
    npc = engine.npcs[npc_id]
    prof = npc_profile(ch)
    state = npc_state(engine, npc)

    pub_mems = await memory_manager.list_public(db, npc_id, limit=10)
    priv_mems = await repo.list_memories(db, scope="private", session_id=session_id, npc_id=npc_id, limit=10) if session_id else []
    mems = sorted(priv_mems + pub_mems, key=lambda m: (m.importance, m.created_at), reverse=True)[:14]

    rel_rows = await repo.list_relationships(db, "public", source_id=npc_id)
    relationships = []
    for r in rel_rows:
        target_name = engine.characters.get(r.target_id, {}).get("name", r.target_id)
        relationships.append(to_out(r, target_name).model_dump())

    player_rel = None
    if session_id:
        pr = await repo.get_relationship(db, session_id, npc_id, "player")
        if pr is not None:
            player_rel = to_out(pr, "玩家").model_dump()

    actions = await repo.recent_actions(db, npc_id, limit=24)
    private_count = await repo.count_memories(db, scope="private", session_id=session_id, npc_id=npc_id) if session_id else 0
    public_count = await repo.count_memories(db, scope="public", session_id="public", npc_id=npc_id)

    return {
        "npc_id": npc_id, "name": ch["name"], "english_name": ch.get("english_name", ""),
        "occupation": ch.get("occupation", ""), "theme_color": prof["theme_color"],
        "online": True, "profile": prof, "state": state,
        "schedule": engine.schedule_items(npc_id),
        "memories": [memory_out(m) for m in mems],
        "relationships": relationships,
        "player_relationship": player_rel,
        "actions": [action_log_out(a) for a in actions],
        "reason": npc.reason, "decision_source": npc.decision_source,
        "today_actions": npc.today_action_count, "memory_count": public_count + private_count,
    }
