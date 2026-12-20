"""社会关系系统：多维关系、等级、信号规则、每日上限与衰减。"""
from __future__ import annotations

import random
from datetime import datetime, timedelta, timezone

from sqlalchemy.ext.asyncio import AsyncSession

from app.database import repositories as repo
from app.database.models import Relationship, utcnow
from app.schemas.common import RelationshipOut

LEVELS: list[tuple[int, str]] = [
    (0, "陌生人"), (20, "认识"), (40, "普通朋友"), (60, "好朋友"), (80, "亲密朋友"), (95, "挚友"),
]

# 模型只能给出信号，具体数值由规则决定
SIGNAL_RULES: dict[str, dict] = {
    "neutral": {"affection": (0, 1), "trust": (0, 0), "respect": (0, 0), "familiarity": (1, 2), "conflict": (0, 0)},
    "friendly": {"affection": (1, 2), "trust": (1, 1), "respect": (0, 1), "familiarity": (1, 2), "conflict": (0, 0)},
    "sharing": {"affection": (1, 3), "trust": (1, 1), "respect": (1, 1), "familiarity": (1, 2), "conflict": (0, 0)},
    "gift": {"affection": (3, 5), "trust": (1, 2), "respect": (0, 1), "familiarity": (1, 2), "conflict": (0, 0)},
    "deep": {"affection": (5, 10), "trust": (3, 5), "respect": (2, 3), "familiarity": (2, 3), "conflict": (0, 0)},
    "cold": {"affection": (-3, -1), "trust": (-2, -1), "respect": (-1, 0), "familiarity": (0, 0), "conflict": (0, 1)},
    "conflict": {"affection": (-8, -3), "trust": (-5, -2), "respect": (-3, -1), "familiarity": (0, 0), "conflict": (3, 8)},
}

VALID_SIGNALS = set(SIGNAL_RULES)
DAILY_CAP = 20  # 每个会话-角色每日好感变化上限（绝对值）


def level_of(affection: int) -> tuple[int, str]:
    idx = 0
    for i, (threshold, _name) in enumerate(LEVELS):
        if affection >= threshold:
            idx = i
    return idx, LEVELS[idx][1]


def clamp(v: float, lo: int = 0, hi: int = 100) -> int:
    return int(max(lo, min(hi, round(v))))


async def apply_signal(db: AsyncSession, *, session_id: str, source_id: str, target_id: str, signal: str,
                       game_day: int, rng: random.Random | None = None, public: bool = False) -> tuple[Relationship, dict, bool]:
    """按规则应用关系变化，返回 (关系, 变化量, 是否被上限截断)。"""
    rng = rng or random.Random()
    signal = signal if signal in SIGNAL_RULES else "neutral"
    rel = await repo.ensure_relationship(db, session_id, source_id, target_id)
    if rel.daily_delta_day != game_day:
        rel.daily_delta_day = game_day
        rel.daily_delta = 0

    rule = SIGNAL_RULES[signal]
    changes: dict[str, int] = {}
    for attr, (lo, hi) in rule.items():
        changes[attr] = rng.randint(lo, hi)

    # 重复行为衰减：短时间内重复同一正向信号，好感增益减半
    now = utcnow()
    if rel.last_signal == signal and rel.last_interaction_at is not None and signal not in ("cold", "conflict"):
        last = rel.last_interaction_at
        if last.tzinfo is None:
            last = last.replace(tzinfo=timezone.utc)
        if now - last < timedelta(hours=1):
            if changes["affection"] > 0:
                changes["affection"] = max(1, changes["affection"] // 2)

    # 每日好感变化上限
    capped = False
    if not public:
        delta = changes["affection"]
        projected = rel.daily_delta + delta
        if projected > DAILY_CAP:
            changes["affection"] = max(0, DAILY_CAP - rel.daily_delta)
            capped = True
        elif projected < -DAILY_CAP:
            changes["affection"] = min(0, -DAILY_CAP - rel.daily_delta)
            capped = True
        rel.daily_delta += changes["affection"]

    rel.affection = clamp(rel.affection + changes["affection"])
    rel.trust = clamp(rel.trust + changes["trust"])
    rel.respect = clamp(rel.respect + changes["respect"])
    rel.familiarity = clamp(rel.familiarity + changes["familiarity"])
    rel.conflict = clamp(rel.conflict + changes["conflict"])
    rel.interactions_count += 1
    rel.last_signal = signal
    rel.last_interaction_at = now
    rel.updated_at = now
    await db.flush()
    return rel, changes, capped


def to_out(rel: Relationship, target_name: str = "") -> RelationshipOut:
    idx, name = level_of(rel.affection)
    return RelationshipOut(
        source_id=rel.source_id, target_id=rel.target_id, target_name=target_name,
        affection=rel.affection, trust=rel.trust, respect=rel.respect, familiarity=rel.familiarity,
        conflict=rel.conflict, level=name, level_index=idx, interactions_count=rel.interactions_count,
        last_interaction_at=rel.last_interaction_at.isoformat() if rel.last_interaction_at else None,
    )
