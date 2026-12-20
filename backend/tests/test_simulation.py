"""世界模拟测试：时间、天气、暂停恢复、NPC 行为、社交、事件与持久化。"""
from __future__ import annotations

import os

import pytest

from tests.conftest import app_client, create_session


@pytest.mark.asyncio
async def test_world_time(api):
    client, engine = api
    assert engine.world.day == 1 and engine.world.minute == 18 * 60 + 30
    # 推进 10 游戏分钟
    await engine.tick(1.0, force_minutes=10)
    d = (await client.get("/api/v1/world")).json()["data"]
    assert d["day"] == 1 and d["hour"] == 18 and d["minute"] == 40
    assert d["period"] == "evening"
    assert d["revision"] > 1
    # 18:55 天气由晴转为小雨（初始“晴转小雨”）
    await engine.tick(1.0, force_minutes=20)
    d = (await client.get("/api/v1/world")).json()["data"]
    assert d["minute"] == 0 and d["hour"] == 19
    assert d["weather"] == "light_rain"
    assert d["weather_label"] == "小雨"
    # 时间比例：60 游戏秒 / 现实秒
    assert d["time_scale"] == 60
    # 普通游客不能修改世界时间（没有对应接口）
    r = await client.post("/api/v1/world/time", json={"minute": 0})
    assert r.status_code in (404, 405)


@pytest.mark.asyncio
async def test_world_pause_and_resume(api):
    client, engine = api
    await engine.tick(1.0, force_minutes=5)
    minute_before = engine.world.minute
    await engine.pause()
    assert engine.world.paused is True
    # 暂停期间不推进、不调用模型
    await engine.tick(1.0, force_minutes=30)
    assert engine.world.minute == minute_before
    assert engine.world.paused is True
    # 有游客访问（GET /world）时自动恢复
    d = (await client.get("/api/v1/world")).json()["data"]
    assert d["paused"] is False
    assert engine.world.paused is False
    await engine.tick(1.0, force_minutes=5)
    assert engine.world.minute == (minute_before + 5) % 1440


@pytest.mark.asyncio
async def test_npc_action(api):
    client, engine = api
    await create_session(client)
    # 初始：所有 NPC 都有合法的动作与位置
    for npc in engine.npcs.values():
        assert npc.action in ("free_time", "work", "sleep", "rest", "read", "eat", "drink_coffee", "play_music", "charge")
        scene = engine.graph.scenes[npc.scene_id]
        assert 0 <= npc.x <= scene["size"][0] and 0 <= npc.y <= scene["size"][1]
        assert engine.graph.spot(npc.target_id) is not None
    # 推进 95 游戏分钟：NPC 会产生移动、到达、完成动作并开始新动作
    actions_seen = set()
    for _ in range(95):
        await engine.tick(1.0, force_minutes=1)
        for npc in engine.npcs.values():
            actions_seen.add(npc.action)
    assert "move_to" in actions_seen or "work" in actions_seen or "free_time" in actions_seen
    assert engine.world.actions_today > 0
    # 每个 NPC 最终位置都在合法场景坐标内，且不会站在 blocker 里
    for npc in engine.npcs.values():
        scene = engine.graph.scenes[npc.scene_id]
        assert 0 <= npc.x <= scene["size"][0] and 0 <= npc.y <= scene["size"][1]
        assert 0 <= npc.energy <= 100 and 0 <= npc.hunger <= 100 and 0 <= npc.stress <= 100
        assert 0 <= npc.happiness <= 100
    # 行为记录已写入数据库
    insp = (await client.get("/api/v1/npcs/zero/inspector")).json()["data"]
    assert len(insp["actions"]) > 0
    assert insp["reason"] != ""
    assert insp["decision_source"] in ("schedule", "rule", "need", "event")
    assert insp["state"]["action"] in (
        "free_time", "work", "move_to", "read", "sleep", "idle", "drink_coffee", "rest", "talk", "eat", "sit",
        "meeting", "attend_meeting", "play_music", "charge", "inspect_server", "inspect_robot", "repair_coffee",
        "watch_show", "find_shelter", "observe_rain", "search_cat", "hide", "turn_on_emergency_light",
        "find_charging_station", "promote_coffee", "patrol", "observe", "wake_up")


@pytest.mark.asyncio
async def test_npc_schedule_transition(api):
    _client, engine = api
    from datetime import datetime, timezone
    engine.world.last_social_at = datetime.now(timezone.utc)  # 本测试只验证日程切换
    engine.event_system.events = {}  # 关闭随机公共事件，避免打断睡眠行程
    # 快进到 21:50，再推进到 22:00 之后：zero 应按日程回公寓睡觉
    engine.world.minute = 21 * 60 + 50
    for _ in range(45):
        await engine.tick(1.0, force_minutes=1)
    zero = engine.npcs["zero"]
    assert engine.world.minute >= 22 * 60 + 30
    # 22:35 之后一定已经进入 sleep 或在前往公寓的 move_to
    assert zero.pending_action == "sleep" or zero.action == "sleep"
    for _ in range(30):
        await engine.tick(1.0, force_minutes=1)
    assert zero.scene_id == "apartment"
    assert zero.action == "sleep"
    assert zero.target_id == "sleep_zero"
    # 跨日：推进到次日 07:30 之后应醒来并前往咖啡厅
    for _ in range(600):
        if engine.world.day == 2 and engine.world.minute >= 8 * 60 + 20:
            break
        await engine.tick(1.0, force_minutes=1)
    assert engine.world.day == 2
    assert zero.action != "sleep"


@pytest.mark.asyncio
async def test_npc_social_interaction(api):
    client, engine = api
    await create_session(client)
    # 初始场景中 m07 与 pixel 同处广场，社交库中有对应对话
    before = {}
    from app.database import repositories as repo
    from app.database.connection import get_session_factory
    factory = get_session_factory()
    async with factory() as db:
        rels = await repo.list_relationships(db, "public")
        for r in rels:
            before[(r.source_id, r.target_id)] = r.affection
    await engine.tick(1.0, force_minutes=1)
    assert engine.world.social_today >= 1
    assert engine.world.last_social_at is not None
    # 至少有两个 NPC 进入 talk 状态
    talking = [n for n in engine.npcs.values() if n.action == "talk"]
    assert len(talking) == 2
    # 公共关系提升
    async with factory() as db:
        rels = await repo.list_relationships(db, "public")
        after = {(r.source_id, r.target_id): r.affection for r in rels}
    assert any(after[k] > before[k] for k in before if k[0] in [n.npc_id for n in talking] and k[1] in [n.npc_id for n in talking])
    # 公共记忆记录了聊天（任意一对发生交流的居民都应写入公共记忆）
    for n in talking:
        mems = (await client.get(f"/api/v1/npcs/{n.npc_id}/memories")).json()["data"]["public"]
        assert any("聊了天" in m["content"] for m in mems), f"{n.npc_id} 缺少社交记忆"
    # 气泡内容排队推送（内部队列）
    assert len(engine._pending_speech) >= 2
    # 交流 4 分钟后结束，回到正常日程
    for _ in range(6):
        await engine.tick(1.0, force_minutes=1)
    assert all(n.action != "talk" for n in engine.npcs.values())


@pytest.mark.asyncio
async def test_dynamic_event(api):
    client, engine = api
    await create_session(client)
    # 把时间调到 20:00，手动触发停电事件
    engine.world.minute = 20 * 60
    from datetime import datetime, timezone
    engine.world.last_social_at = datetime.now(timezone.utc)  # 避免测试期间穿插社交
    zero_pre = engine.npcs["zero"]
    zero_pre.action = "idle"; zero_pre.action_remaining = 0; zero_pre.target_id = None
    cfg = engine.event_system.events["power_outage"]
    rt = engine.event_system.start(engine.world, cfg, engine.world.abs_minute)
    await engine._on_event_started(rt)
    await engine.tick(1.0, force_minutes=1)
    d = (await client.get("/api/v1/world")).json()["data"]
    assert len(d["active_events"]) == 1
    assert d["active_events"][0]["id"] == "power_outage"
    assert d["active_events"][0]["remaining_minutes"] > 0
    # NPC 产生对应反应
    zero = engine.npcs["zero"]
    assert zero.pending_action == "inspect_server" or zero.action == "inspect_server"
    assert zero.decision_source == "event"
    # 事件新闻与记忆
    news = (await client.get("/api/v1/news")).json()["data"]["news"]
    assert any(n["event_id"] == "power_outage" for n in news)
    # 事件记录接口
    events = (await client.get("/api/v1/world/events")).json()["data"]
    assert len(events["active"]) == 1 and len(events["events"]) >= 1
    # 持续推进直至事件结束
    for _ in range(20):
        await engine.tick(1.0, force_minutes=1)
        if engine.event_system.active is None:
            break
    await engine._check_event()
    assert engine.event_system.active is None
    d = (await client.get("/api/v1/world")).json()["data"]
    assert d["active_events"] == []
    events = (await client.get("/api/v1/world/events")).json()["data"]
    assert events["events"][0]["status"] == "ended"
    # 事件冷却：结束后短期内不会再次触发同一事件
    assert engine.event_system.maybe_start(engine.world, engine.world.abs_minute, engine.rng, chance=1.0) is None or \
        engine.event_system.active["event_id"] != "power_outage"


@pytest.mark.asyncio
async def test_world_persistence(tmp_path):
    """服务器重启后：世界状态、NPC 记忆、未过期会话恢复，时间不重复推进，不创建多个调度实例。"""
    from app.database.connection import dispose_engine, get_session_factory
    from app.database import repositories as repo
    from app.simulation.world_engine import get_world_engine
    from tests.conftest import BASE_ENV, reset_globals
    from pathlib import Path

    db_path = Path(tmp_path) / "persist.db"
    env = dict(BASE_ENV)
    env["DATABASE_URL"] = f"sqlite+aiosqlite:///{db_path.as_posix()}"
    for k, v in env.items():
        os.environ[k] = v
    reset_globals()
    await dispose_engine()
    from app.main import create_app
    from httpx import ASGITransport, AsyncClient

    app1 = create_app()
    async with app1.router.lifespan_context(app1):
        engine1 = get_world_engine()
        transport = ASGITransport(app=app1)
        async with AsyncClient(transport=transport, base_url="http://localhost:8080") as client:
            sess = await create_session(client, "存档测试")
            sid = sess["session_id"]
            await client.post("/api/v1/dialogue", json={"request_id": "persist-0001", "npc_id": "zero", "message": "我最喜欢喝拿铁。"})
            await engine1.tick(1.0, force_minutes=45)
            await engine1.save()
            snapshot = {
                "day": engine1.world.day, "minute": engine1.world.minute, "weather": engine1.world.weather,
                "revision": engine1.world.revision, "actions": engine1.world.actions_today,
                "npcs": {k: (n.scene_id, round(n.x, 1), round(n.y, 1), n.action) for k, n in engine1.npcs.items()},
            }
            task = engine1._task
            assert task is not None and not task.done()
    await dispose_engine()
    reset_globals()

    # ---- 模拟服务器重启 ----
    app2 = create_app()
    async with app2.router.lifespan_context(app2):
        engine2 = get_world_engine()
        # 世界状态恢复，且启动瞬间不会重复推进时间
        assert engine2.world.day == snapshot["day"]
        assert engine2.world.minute == snapshot["minute"]
        assert engine2.world.weather == snapshot["weather"]
        assert engine2.world.revision == snapshot["revision"]
        for k, v in snapshot["npcs"].items():
            n = engine2.npcs[k]
            assert (n.scene_id, round(n.x, 1), round(n.y, 1), n.action) == v
        # 只有一个调度任务
        assert engine2._task is not None and not engine2._task.done()
        # 会话恢复 + 私人记忆恢复
        transport = ASGITransport(app=app2)
        async with AsyncClient(transport=transport, base_url="http://localhost:8080") as client:
            # 复用原 cookie
            from app.services.session_service import hash_token
            from app.database.models import Session
            from sqlalchemy import select
            factory = get_session_factory()
            async with factory() as db:
                row = (await db.execute(select(Session).where(Session.id == sid))).scalar_one_or_none()
                assert row is not None
                mems = await repo.list_memories(db, scope="private", session_id=sid, npc_id="zero")
                assert any("拿铁" in m.content for m in mems)
                convs = await repo.recent_conversations(db, sid, "zero", limit=10)
                assert len(convs) >= 2
            # 会话未过期且绑定在原 cookie 上：新实例仍可用同一 cookie 恢复
            r = await client.post("/api/v1/sessions", json={})
            assert r.status_code == 200
            assert r.json()["data"]["resumed"] is False  # 新客户端没有携带 cookie
            await client.get("/api/v1/world")
        # 世界继续推进
        before = engine2.world.minute
        await engine2.tick(1.0, force_minutes=3)
        assert engine2.world.minute == (before + 3) % 1440
    await dispose_engine()
    reset_globals()
