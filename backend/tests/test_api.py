"""API 基础接口、世界初始化、NPC 资料/日程/交互与 WebSocket 测试。"""
from __future__ import annotations

import asyncio
import json
import socket

import pytest
import websockets

from tests.conftest import app_client, create_session


@pytest.mark.asyncio
async def test_health(api):
    client, _engine = api
    r = await client.get("/api/health")
    assert r.status_code == 200
    body = r.json()
    assert body["success"] is True
    d = body["data"]
    assert d["status"] == "ok"
    assert d["db"] == "ok"
    assert d["world_ready"] is True
    assert d["ai_mode"] == "demo"
    assert d["helloagents_installed"] is True


@pytest.mark.asyncio
async def test_world_initialization(api):
    client, engine = api
    r = await client.get("/api/v1/world")
    assert r.status_code == 200
    d = r.json()["data"]
    # 初始世界：第 1 天 18:30，晴转小雨
    assert d["day"] == 1
    assert d["hour"] == 18 and d["minute"] == 30
    assert d["weather"] == "clear" and d["next_weather"] == "light_rain"
    assert d["period"] == "evening"
    assert len(d["npcs"]) == 7
    ids = {n["id"] for n in d["npcs"]}
    assert ids == {"zero", "rain", "chen", "summer", "m07", "echo", "pixel"}
    assert d["active_events"] == []
    assert d["revision"] >= 1
    # 统计接口
    r = await client.get("/api/v1/world/stats")
    s = r.json()["data"]
    assert s["residents"] == 7
    assert s["ai_status"] == "Demo Mode"
    assert sum(s[k] for k in ("working", "moving", "resting", "socializing", "other")) == 7


@pytest.mark.asyncio
async def test_npc_profile(api):
    client, _engine = api
    r = await client.get("/api/v1/npcs")
    assert r.status_code == 200
    npcs = r.json()["data"]["npcs"]
    assert len(npcs) == 7
    zero = next(n for n in npcs if n["profile"]["id"] == "zero")
    assert zero["profile"]["name"] == "林零"
    assert zero["profile"]["occupation"] == "AI工程师"
    assert "理性" in zero["profile"]["traits"]
    assert zero["profile"]["theme_color"] == "#00F5FF"
    pixel = next(n for n in npcs if n["profile"]["id"] == "pixel")
    assert pixel["profile"]["is_cat"] is True
    m07 = next(n for n in npcs if n["profile"]["id"] == "m07")
    assert m07["profile"]["is_robot"] is True
    # 单人详情
    r = await client.get("/api/v1/npcs/rain")
    assert r.json()["data"]["profile"]["name"] == "小雨"
    assert len(r.json()["data"]["schedule"]) == 9
    # 不存在的角色
    r = await client.get("/api/v1/npcs/nobody")
    assert r.status_code == 404
    assert r.json()["error"]["code"] == "NPC_NOT_FOUND"


@pytest.mark.asyncio
async def test_npc_schedule(api):
    client, _engine = api
    r = await client.get("/api/v1/npcs/zero/schedule")
    assert r.status_code == 200
    d = r.json()["data"]
    assert d["current_time"] == "18:30"
    sched = d["schedule"]
    assert len(sched) == 9
    current = [s for s in sched if s["status"] == "current"]
    assert len(current) == 1
    assert current[0]["time"] == "18:00" and current[0]["action"] == "free_time"
    assert current[0]["location"] == "plaza_bench_01"
    assert current[0]["scene_id"] == "town"
    # 已完成 / 下一步
    statuses = [s["status"] for s in sched]
    assert "done" in statuses and "next" in statuses
    nxt = [s for s in sched if s["status"] == "next"][0]
    assert nxt["time"] == "20:00"


@pytest.mark.asyncio
async def test_npc_action(api):
    client, engine = api
    sess = await create_session(client, "测试员")
    assert sess["resumed"] is False
    # 赠送礼物：好感提升、写入记忆
    r = await client.post("/api/v1/interactions", json={"type": "give_gift", "npc_id": "zero", "item": "黑咖啡"})
    assert r.status_code == 200
    d = r.json()["data"]
    assert d["type"] == "give_gift"
    assert d["relationship"]["affection"] >= 35
    assert d["changes"]["affection"] >= 3
    assert d["memory_saved"] is True
    assert "咖啡" in d["reply"] or "谢" in d["reply"]
    # 只有 Pixel 能被摸头
    r = await client.post("/api/v1/interactions", json={"type": "pet", "npc_id": "zero"})
    assert r.status_code == 400
    r = await client.post("/api/v1/interactions", json={"type": "pet", "npc_id": "pixel"})
    assert r.status_code == 200
    assert "喵" in r.json()["data"]["reply"]
    # 无效物品
    r = await client.post("/api/v1/interactions", json={"type": "give_gift", "npc_id": "zero", "item": "核弹"})
    assert r.status_code == 400
    # 记忆已保存
    r = await client.get("/api/v1/npcs/zero/memories")
    d = r.json()["data"]
    assert any("黑咖啡" in m["content"] for m in d["private"])
    assert len(d["public"]) > 0
    # 任务“和一位居民打个招呼”已完成
    tasks = (await client.get("/api/v1/tasks")).json()["data"]["tasks"]
    greet = next(t for t in tasks if t["task_key"] == "greet_resident")
    assert greet["status"] == "done"
    # 关系接口
    rels = (await client.get("/api/v1/relationships")).json()["data"]
    assert len(rels["public"]) >= 40
    assert any(r["npc_id"] == "zero" for r in rels["player"])
    # 消息、新闻
    msgs = (await client.get("/api/v1/messages")).json()["data"]["messages"]
    assert any(m["npc_id"] == "system" for m in msgs)
    news = (await client.get("/api/v1/news")).json()["data"]
    assert len(news["news"]) >= 4


@pytest.mark.asyncio
async def test_world_events_and_observer_api(api):
    client, engine = api
    sess = await create_session(client)
    assert sess["session_id"]
    r = await client.get("/api/v1/npcs/zero/inspector")
    assert r.status_code == 200
    d = r.json()["data"]
    for key in ("profile", "state", "schedule", "memories", "relationships", "actions",
                "reason", "decision_source", "today_actions", "memory_count"):
        assert key in d
    # 不应暴露任何敏感内部字段
    text = json.dumps(d, ensure_ascii=False)
    for forbidden in ("api_key", "system_prompt", "llm_base_url", "password", "traceback"):
        assert forbidden not in text
    # 触发一次事件后查看事件记录
    events = (await client.get("/api/v1/world/events")).json()["data"]
    assert "active" in events and "events" in events
    # 观察器不存在的 NPC
    r = await client.get("/api/v1/npcs/ghost/inspector")
    assert r.status_code == 404


@pytest.mark.asyncio
async def test_websocket_connection(tmp_path):
    """启动真实 uvicorn 服务，验证 WebSocket 握手、快照与心跳。"""
    import uvicorn

    from tests.conftest import BASE_ENV, reset_globals

    sock = socket.socket()
    sock.bind(("127.0.0.1", 0))
    port = sock.getsockname()[1]
    sock.close()

    import os
    from pathlib import Path
    env = dict(BASE_ENV)
    env["DATABASE_URL"] = f"sqlite+aiosqlite:///{(Path(tmp_path) / 'ws.db').as_posix()}"
    env["WORLD_TICK_INTERVAL_SECONDS"] = "0.5"
    for k, v in env.items():
        os.environ[k] = v
    reset_globals()
    from app.main import create_app
    app = create_app()
    config = uvicorn.Config(app, host="127.0.0.1", port=port, log_level="warning", lifespan="on")
    server = uvicorn.Server(config)
    task = asyncio.create_task(server.serve())
    try:
        for _ in range(100):
            if server.started:
                break
            await asyncio.sleep(0.05)
        assert server.started
        async with websockets.connect(f"ws://127.0.0.1:{port}/ws/world", origin="http://localhost:8080") as ws:
            first = json.loads(await asyncio.wait_for(ws.recv(), timeout=5))
            assert first["type"] == "world.snapshot"
            assert first["data"]["world"]["day"] == 1
            assert len(first["data"]["world"]["npcs"]) == 7
            assert "stats" in first["data"]
            await ws.send(json.dumps({"type": "ping", "t": 123}))
            got_pong = False
            for _ in range(12):
                msg = json.loads(await asyncio.wait_for(ws.recv(), timeout=5))
                if msg["type"] == "system.heartbeat" and msg["data"].get("pong"):
                    got_pong = True
                    break
            assert got_pong
            # 公共推送不得包含私人对话 / 记忆字段
            assert "private" not in json.dumps(first["data"]["world"])
    finally:
        server.should_exit = True
        try:
            await asyncio.wait_for(task, timeout=10)
        except Exception:
            task.cancel()
        from app.database.connection import dispose_engine
        await dispose_engine()
        reset_globals()
