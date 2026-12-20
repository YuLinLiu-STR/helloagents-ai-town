"""记忆评分与中文关键词检索。

Score = relevance*0.45 + importance*0.30 + recency*0.15 + emotional_intensity*0.10
"""
from __future__ import annotations

import math
import re
from datetime import datetime, timezone

STOPWORDS = {
    "什么", "怎么", "这个", "那个", "我们", "你们", "他们", "一个", "一下", "可以", "还是", "就是",
    "不是", "没有", "知道", "觉得", "现在", "今天", "明天", "昨天", "然后", "但是", "因为", "所以",
    "如果", "已经", "自己", "喜欢", "记得", "还记", "我的", "你的", "他的", "她的", "吗？", "你呢",
}

EMOTION_INTENSITY = {
    "happy": 0.8, "excited": 0.9, "grateful": 0.85, "warm": 0.8, "love": 1.0,
    "sad": 0.8, "angry": 0.9, "anxious": 0.75, "tired": 0.6, "cold": 0.6,
    "neutral": 0.4, "calm": 0.45, "curious": 0.55, "confident": 0.55,
}


def tokenize(text: str) -> set[str]:
    """中文按二元组切分 + 英文/数字按单词切分。"""
    text = text.lower().strip()
    tokens: set[str] = set()
    for word in re.findall(r"[a-z0-9_]+", text):
        if len(word) >= 2:
            tokens.add(word)
    for seg in re.findall(r"[\u4e00-\u9fff]+", text):
        if len(seg) == 1:
            tokens.add(seg)
        for i in range(len(seg) - 1):
            bg = seg[i:i + 2]
            if bg not in STOPWORDS:
                tokens.add(bg)
    return tokens


def relevance(query: str, content: str, tags: list[str] | None = None) -> float:
    q = tokenize(query)
    if not q:
        return 0.0
    c = tokenize(content)
    for tag in tags or []:
        c |= tokenize(str(tag))
    if not c:
        return 0.0
    overlap = len(q & c)
    if overlap == 0:
        return 0.0
    # 以查询覆盖率为主要指标，兼顾记忆长度
    coverage = overlap / len(q)
    precision = overlap / max(1, min(len(c), len(q) * 2))
    return max(0.0, min(1.0, coverage * 0.8 + precision * 0.2))


def recency(memory_created_at: datetime, now: datetime | None = None, half_life_hours: float = 72.0) -> float:
    now = now or datetime.now(timezone.utc)
    created = memory_created_at
    if created.tzinfo is None:
        created = created.replace(tzinfo=timezone.utc)
    age_hours = max(0.0, (now - created).total_seconds() / 3600.0)
    return float(math.pow(0.5, age_hours / half_life_hours))


def emotional_intensity(emotion: str, importance: int) -> float:
    base = EMOTION_INTENSITY.get(emotion or "neutral", 0.5)
    return max(0.0, min(1.0, base * 0.6 + (importance / 10.0) * 0.4))


def score_memory(query: str, content: str, tags: list[str], importance: int, emotion: str,
                 created_at: datetime, now: datetime | None = None) -> float:
    rel = relevance(query, content, tags)
    imp = max(0.0, min(1.0, importance / 10.0))
    rec = recency(created_at, now)
    emo = emotional_intensity(emotion, importance)
    return rel * 0.45 + imp * 0.30 + rec * 0.15 + emo * 0.10
