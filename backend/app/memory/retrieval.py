"""记忆检索：关键词 + 标签 + 时间衰减 + 重要性 + 情绪强度。"""
from __future__ import annotations

import json
from datetime import datetime

from app.memory.scoring import relevance, score_memory

MAX_RETRIEVE = 5


def parse_tags(tags_json: str | list | None) -> list[str]:
    if isinstance(tags_json, list):
        return tags_json
    if not tags_json:
        return []
    try:
        data = json.loads(tags_json)
        return [str(t) for t in data] if isinstance(data, list) else []
    except Exception:
        return []


def retrieve(memories: list, query: str, top_k: int = MAX_RETRIEVE, now: datetime | None = None) -> list[tuple[object, float]]:
    """对候选记忆打分并返回 Top-K。仅当与查询有相关性时返回。"""
    scored: list[tuple[object, float]] = []
    for m in memories:
        tags = parse_tags(getattr(m, "tags", "[]"))
        rel = relevance(query, m.content, tags)
        if rel <= 0.0:
            continue
        s = score_memory(query, m.content, tags, m.importance, m.emotion, m.created_at, now)
        scored.append((m, s))
    scored.sort(key=lambda x: x[1], reverse=True)
    return scored[:top_k]


def rank_all(memories: list, now: datetime | None = None) -> list[tuple[object, float]]:
    """无查询时按重要性/时间排序（用于观察器展示）。"""
    scored = []
    for m in memories:
        tags = parse_tags(getattr(m, "tags", "[]"))
        s = score_memory("", m.content, tags, m.importance, m.emotion, m.created_at, now)
        scored.append((m, s))
    scored.sort(key=lambda x: x[1], reverse=True)
    return scored
