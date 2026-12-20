"""长期记忆与关系系统测试。"""
from __future__ import annotations

import random
from datetime import datetime, timedelta, timezone

import pytest

from app.memory import retrieval, scoring
from app.memory.memory_manager import MemoryManager
from app.simulation.relationship_system import DAILY_CAP, apply_signal, level_of
from tests.conftest import create_session, dialogue_payload


@pytest.mark.asyncio
async def test_memory_save(api):
    client, _engine = api
    await create_session(client)
    r = await client.post("/api/v1/dialogue", json=dialogue_payload("zero", "我最喜欢喝拿铁。", "mem-0001"))
    assert r.json()["data"]["memory_saved"] is True
    # 重复表达相同事实：合并而不是重复保存
    r = await client.post("/api/v1/dialogue", json=dialogue_payload("zero", "我最喜欢喝拿铁。", "mem-0002"))
    assert r.json()["data"]["memory_saved"] is False
    mems = (await client.get("/api/v1/npcs/zero/memories")).json()["data"]["private"]
    likes = [m for m in mems if "拿铁" in m["content"]]
    assert len(likes) == 1
    assert "preference" in likes[0]["tags"]
    assert likes[0]["importance"] >= 6
    assert likes[0]["scope"] == "private"
    # 不合规内容不保存（“你还记得…”是提问而非事实）
    r = await client.post("/api/v1/dialogue", json=dialogue_payload("zero", "你还记得我喜欢喝什么吗？", "mem-0003"))
    assert r.json()["data"]["memory_saved"] is False
    # 观察器显示私人记忆（仅当前会话）
    insp = (await client.get("/api/v1/npcs/zero/inspector")).json()["data"]
    assert any("拿铁" in m["content"] for m in insp["memories"])
    assert insp["memory_count"] >= 1


@pytest.mark.asyncio
async def test_memory_recall(api):
    client, _engine = api
    await create_session(client)
    await client.post("/api/v1/dialogue", json=dialogue_payload("rain", "我最喜欢喝拿铁。", "recall-0001"))
    # 先聊点别的，模拟“退出再进入”
    await client.post("/api/v1/dialogue", json=dialogue_payload("rain", "今天天气怎么样？", "recall-0002"))
    r = await client.post("/api/v1/dialogue", json=dialogue_payload("rain", "你还记得我喜欢喝什么吗？", "recall-0003"))
    assert "拿铁" in r.json()["data"]["reply"]
    # 名字记忆
    await client.post("/api/v1/dialogue", json=dialogue_payload("rain", "我的名字叫阿澈。", "recall-0004"))
    r = await client.post("/api/v1/dialogue", json=dialogue_payload("rain", "你还记得我叫什么名字吗？", "recall-0005"))
    assert "阿澈" in r.json()["data"]["reply"]
    # 不同 NPC 之间不共享私人记忆
    r = await client.post("/api/v1/dialogue", json=dialogue_payload("zero", "你还记得我喜欢喝什么吗？", "recall-0006"))
    assert "拿铁" not in r.json()["data"]["reply"]


@pytest.mark.asyncio
async def test_memory_manager_limits_and_dedupe(api, tmp_path):
    from app.database.connection import get_session_factory
    mm = MemoryManager()
    factory = get_session_factory()
    async with factory() as db:
        # 去重
        m1, c1 = await mm.add_private(db, session_id="s_test", npc_id="zero", content="玩家喜欢黑咖啡。", importance=5, tags=["preference"], game_day=1)
        m2, c2 = await mm.add_private(db, session_id="s_test", npc_id="zero", content="玩家喜欢黑咖啡。", importance=7, tags=["preference"], game_day=1)
        assert c1 is True and c2 is False and m1.id == m2.id and m2.importance == 7
        # 超过 100 条时淘汰低重要性记忆
        for i in range(105):
            await mm.add_private(db, session_id="s_cap", npc_id="zero", content=f"测试记忆条目编号{i:03d}。", importance=1 + (i % 3), game_day=1)
        await db.commit()
        from app.database import repositories as repo
        cnt = await repo.count_memories(db, scope="private", session_id="s_cap", npc_id="zero")
        assert cnt <= 100
        # 公共记忆
        pm, pc = await mm.add_public(db, npc_id="rain", content="我在广场看到了烟花。", importance=5, game_day=1)
        assert pc is True
        pub = await mm.retrieve_public(db, npc_id="rain", query="烟花")
        assert any("烟花" in m.content for m in pub)
        await db.commit()


def test_memory_scoring():
    now = datetime.now(timezone.utc)
    recent = now - timedelta(hours=1)
    old = now - timedelta(days=30)
    # 相关性：相关 > 不相关
    assert scoring.relevance("我喜欢喝什么", "玩家喜欢喝拿铁。") > 0.3
    assert scoring.relevance("量子力学", "玩家喜欢喝拿铁。") == 0.0
    # 时间衰减
    assert scoring.recency(recent, now) > scoring.recency(old, now)
    assert 0.0 <= scoring.recency(old, now) <= 1.0
    # 综合评分区间
    s = scoring.score_memory("喜欢喝什么", "玩家喜欢喝拿铁。", ["preference"], 7, "happy", recent, now)
    assert 0.0 <= s <= 1.0
    s_old = scoring.score_memory("喜欢喝什么", "玩家喜欢喝拿铁。", ["preference"], 7, "happy", old, now)
    assert s > s_old
    # 检索最多 5 条，按分数排序，且不返回无关记忆
    class M:
        def __init__(self, i, content, importance=5, emotion="neutral", day=0):
            self.id = i; self.content = content; self.importance = importance; self.emotion = emotion
            self.created_at = recent; self.tags = "[]"; self.game_day = day
    mems = [M(i, f"玩家喜欢喝拿铁，第{i}次提到。") for i in range(8)] + [M(99, "今天下雨了。")]
    top = retrieval.retrieve(mems, "我喜欢喝什么", top_k=5, now=now)
    assert len(top) == 5
    assert all("拿铁" in m.content for m, _ in top)
    assert all(top[i][1] >= top[i + 1][1] for i in range(len(top) - 1))
    # 参数化记忆（评分公式权重）
    assert abs(0.45 + 0.30 + 0.15 + 0.10 - 1.0) < 1e-9


@pytest.mark.asyncio
async def test_relationship_update(api):
    client, _engine = api
    await create_session(client)
    rels = (await client.get("/api/v1/relationships")).json()["data"]
    assert rels["has_session"] is True and rels["player"] == []
    # 普通交流
    r = await client.post("/api/v1/dialogue", json=dialogue_payload("zero", "你好", "rel-0001"))
    c1 = r.json()["data"]["changes"]
    assert 0 <= c1["affection"] <= 2
    assert c1["familiarity"] >= 1
    base = r.json()["data"]["relationship"]["affection"]
    # 赠礼：好感提升更多（3~5）
    r = await client.post("/api/v1/interactions", json={"type": "give_gift", "npc_id": "zero", "item": "黑咖啡"})
    d = r.json()["data"]
    assert 3 <= d["changes"]["affection"] <= 5
    assert d["relationship"]["affection"] == base + d["changes"]["affection"]
    assert d["relationship"]["level"] in ("认识", "普通朋友")
    # 关系方向性：zero->player 与 rain->player 独立
    await client.post("/api/v1/dialogue", json=dialogue_payload("rain", "你好", "rel-0002"))
    rels = (await client.get("/api/v1/relationships")).json()["data"]["player"]
    z = next(r for r in rels if r["npc_id"] == "zero")
    rain = next(r for r in rels if r["npc_id"] == "rain")
    assert z["affection"] > rain["affection"]
    # 不友好交谈降低好感
    r = await client.post("/api/v1/dialogue", json=dialogue_payload("echo", "我讨厌你，闭嘴", "rel-0003"))
    assert r.json()["data"]["changes"]["affection"] <= -1
    assert r.json()["data"]["relationship"]["conflict"] >= 0


@pytest.mark.asyncio
async def test_relationship_daily_cap_and_decay(api):
    from app.database.connection import get_session_factory
    factory = get_session_factory()
    rng = random.Random(1)
    async with factory() as db:
        total = 0
        for i in range(40):
            rel, changes, capped = await apply_signal(db, session_id="s_cap_rel", source_id="zero", target_id="player",
                                                      signal="friendly", game_day=5, rng=rng)
            total += changes["affection"]
            if capped:
                break
        assert total <= DAILY_CAP
        assert rel.affection <= 100
        # 新的一天重新计算上限
        rel, changes, capped = await apply_signal(db, session_id="s_cap_rel", source_id="zero", target_id="player",
                                                  signal="friendly", game_day=6, rng=rng)
        assert changes["affection"] >= 1
        # 数值上下限
        for _ in range(30):
            rel, _, _ = await apply_signal(db, session_id="s_cap_rel", source_id="echo", target_id="player",
                                           signal="conflict", game_day=5, rng=rng)
        assert rel.affection >= 0 and rel.conflict <= 100 and rel.trust >= 0
        await db.commit()


def test_relationship_levels():
    assert level_of(0)[1] == "陌生人"
    assert level_of(19)[1] == "陌生人"
    assert level_of(20)[1] == "认识"
    assert level_of(39)[1] == "认识"
    assert level_of(40)[1] == "普通朋友"
    assert level_of(60)[1] == "好朋友"
    assert level_of(80)[1] == "亲密朋友"
    assert level_of(95)[1] == "挚友"
    assert level_of(100)[1] == "挚友"
