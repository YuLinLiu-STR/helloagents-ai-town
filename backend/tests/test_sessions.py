"""会话创建、过期、隔离、去重与限流测试。"""
from __future__ import annotations

from datetime import datetime, timedelta, timezone

import pytest
from httpx import ASGITransport, AsyncClient

from tests.conftest import app_client, create_session, dialogue_payload


@pytest.mark.asyncio
async def test_create_session(api):
    client, _engine = api
    r = await client.post("/api/v1/sessions", json={"nickname": "阿明"})
    assert r.status_code == 200
    d = r.json()["data"]
    assert d["session_id"].startswith("s_")
    assert d["nickname"] == "阿明"
    assert d["resumed"] is False
    assert d["ttl_hours"] == 24
    assert "privacy" in d
    # Cookie 属性：HttpOnly + SameSite=Lax
    set_cookie = r.headers.get("set-cookie", "")
    assert "HttpOnly" in set_cookie and "samesite=lax" in set_cookie.lower()
    # 再次调用恢复同一会话
    r2 = await client.post("/api/v1/sessions", json={})
    d2 = r2.json()["data"]
    assert d2["resumed"] is True
    assert d2["session_id"] == d["session_id"]
    assert d2["nickname"] == "阿明"
    # 删除会话
    r3 = await client.delete("/api/v1/sessions/current")
    assert r3.status_code == 200 and r3.json()["data"]["deleted"] is True
    r4 = await client.get("/api/v1/messages")
    assert r4.status_code == 401
    assert r4.json()["error"]["code"] == "SESSION_REQUIRED"


@pytest.mark.asyncio
async def test_session_expiration(tmp_path):
    async with app_client(tmp_path) as (client, _engine):
        d = await create_session(client)
        sid = d["session_id"]
        # 手动把会话过期时间改到过去
        from sqlalchemy import update
        from app.database.connection import get_session_factory
        from app.database.models import Session

        factory = get_session_factory()
        async with factory() as db:
            await db.execute(update(Session).where(Session.id == sid).values(
                expires_at=datetime.now(timezone.utc) - timedelta(hours=1)))
            await db.commit()
        # 过期会话无法访问私人接口
        r = await client.get("/api/v1/messages")
        assert r.status_code == 401
        # 再次 POST /sessions 会清理过期数据并创建新会话
        r = await client.post("/api/v1/sessions", json={})
        assert r.status_code == 200
        assert r.json()["data"]["resumed"] is False
        assert r.json()["data"]["session_id"] != sid
        # 过期数据已被清理
        from app.database import repositories as repo
        async with factory() as db:
            assert await repo.get_session_by_id(db, sid) is None
            old_msgs = await repo.list_messages(db, sid)
            assert old_msgs == []
            old_tasks = await repo.list_tasks(db, sid)
            assert old_tasks == []


@pytest.mark.asyncio
async def test_session_isolation(api, tmp_path):
    """游客 A 的姓名、偏好、对话内容不能泄露给游客 B。"""
    client_a, _engine = api
    a = await create_session(client_a, "游客A")
    # 游客 A 告诉 zero 自己的名字和喜好
    r = await client_a.post("/api/v1/dialogue", json=dialogue_payload("zero", "我叫小明，我最喜欢喝拿铁。", "iso-a-0001"))
    assert r.status_code == 200
    assert r.json()["data"]["memory_saved"] is True

    # 游客 B：全新客户端（独立 cookie，同一应用实例）
    app = client_a._transport.app
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://localhost:8080") as client_b:
        b = await create_session(client_b, "游客B")
        assert b["session_id"] != a["session_id"]
        r = await client_b.post("/api/v1/dialogue", json=dialogue_payload("zero", "你还记得我叫什么名字吗？", "iso-b-0001"))
        assert r.status_code == 200
        reply_b = r.json()["data"]["reply"]
        assert "小明" not in reply_b
        assert "拿铁" not in reply_b
        # 游客 B 的观察器不包含 A 的私人记忆
        insp = (await client_b.get("/api/v1/npcs/zero/inspector")).json()["data"]
        text = str(insp["memories"])
        assert "小明" not in text and "拿铁" not in text
        mems = (await client_b.get("/api/v1/npcs/zero/memories")).json()["data"]
        assert mems["private"] == []
        # 游客 B 的关系独立于游客 A
        rel_b = (await client_b.get("/api/v1/relationships")).json()["data"]
        rel_a = (await client_a.get("/api/v1/relationships")).json()["data"]
        zero_b = next(r for r in rel_b["player"] if r["npc_id"] == "zero")
        zero_a = next(r for r in rel_a["player"] if r["npc_id"] == "zero")
        # 此时双方各只有自己的一次交流；B 的数据不包含 A 的任何内容
        zero_b = next(r for r in rel_b["player"] if r["npc_id"] == "zero")
        zero_a = next(r for r in rel_a["player"] if r["npc_id"] == "zero")
        assert zero_b["interactions_count"] == 1
        assert zero_a["interactions_count"] == 1
        # 游客 B 的对话历史只包含 B 自己的那两句，不包含 A 的内容
        hist_b = (await client_b.get("/api/v1/dialogue/zero")).json()["data"]["messages"]
        assert len(hist_b) == 2
        assert all("小明" not in m["content"] and "拿铁" not in m["content"] for m in hist_b)
        # 而游客 A 自己仍然记得，且 A 的关系继续独立累计
        r = await client_a.post("/api/v1/dialogue", json=dialogue_payload("zero", "你还记得我叫什么名字吗？", "iso-a-0002"))
        assert "小明" in r.json()["data"]["reply"]
        r = await client_a.post("/api/v1/dialogue", json=dialogue_payload("zero", "你还记得我喜欢喝什么吗？", "iso-a-0003"))
        assert "拿铁" in r.json()["data"]["reply"]
        hist_a = (await client_a.get("/api/v1/dialogue/zero")).json()["data"]["messages"]
        assert len(hist_a) >= 6
        rel_a2 = (await client_a.get("/api/v1/relationships")).json()["data"]["player"]
        zero_a2 = next(r for r in rel_a2 if r["npc_id"] == "zero")
        assert zero_a2["interactions_count"] == 3
        assert zero_a2["affection"] > zero_b["affection"]
        # B 的关系没有被 A 的后续交流影响
        rel_b2 = (await client_b.get("/api/v1/relationships")).json()["data"]["player"]
        zero_b2 = next(r for r in rel_b2 if r["npc_id"] == "zero")
        assert zero_b2["interactions_count"] == 1
        assert zero_b2["affection"] == zero_b["affection"]


@pytest.mark.asyncio
async def test_duplicate_request(api):
    client, engine = api
    await create_session(client)
    payload = dialogue_payload("rain", "你好呀", "dup-request-0001")
    r1 = await client.post("/api/v1/dialogue", json=payload)
    assert r1.status_code == 200
    d1 = r1.json()["data"]
    rel1 = d1["relationship"]["affection"]
    dialogs1 = engine.world.dialogues_today
    # 相同 request_id 重放：返回相同结果，不重复计费/加好感/写记忆
    r2 = await client.post("/api/v1/dialogue", json=payload)
    assert r2.status_code == 200
    assert r2.json()["data"] == d1
    assert engine.world.dialogues_today == dialogs1
    rels = (await client.get("/api/v1/relationships")).json()["data"]["player"]
    rain_rel = next(r for r in rels if r["npc_id"] == "rain")
    assert rain_rel["affection"] == rel1
    hist = (await client.get("/api/v1/dialogue/rain")).json()["data"]["messages"]
    assert len(hist) == 2


@pytest.mark.asyncio
async def test_rate_limit(tmp_path):
    async with app_client(tmp_path, SESSION_CHAT_PER_MINUTE="2", IP_CHAT_PER_MINUTE="100",
                          SESSION_CHAT_PER_HOUR="100") as (client, _engine):
        await create_session(client)
        r1 = await client.post("/api/v1/dialogue", json=dialogue_payload("rain", "你好", "rate-request-0001"))
        r2 = await client.post("/api/v1/dialogue", json=dialogue_payload("rain", "在吗", "rate-request-0002"))
        r3 = await client.post("/api/v1/dialogue", json=dialogue_payload("rain", "今天天气不错", "rate-request-0003"))
        assert r1.status_code == 200 and r2.status_code == 200
        assert r3.status_code == 429
        body = r3.json()
        assert body["success"] is False
        assert body["error"]["code"] == "RATE_LIMITED"
        assert body["error"]["retry_after"] >= 1
        # 其他 NPC 也受同一会话限流
        r4 = await client.post("/api/v1/dialogue", json=dialogue_payload("zero", "你好", "rate-request-0004"))
        assert r4.status_code == 429


@pytest.mark.asyncio
async def test_ip_rate_limit(tmp_path):
    async with app_client(tmp_path, SESSION_CHAT_PER_MINUTE="100", IP_CHAT_PER_MINUTE="1",
                          SESSION_CHAT_PER_HOUR="100") as (client, _engine):
        await create_session(client)
        r1 = await client.post("/api/v1/dialogue", json=dialogue_payload("rain", "你好", "ip-request-0001"))
        r2 = await client.post("/api/v1/dialogue", json=dialogue_payload("zero", "你好", "ip-request-0002"))
        assert r1.status_code == 200
        assert r2.status_code == 429


@pytest.mark.asyncio
async def test_cross_origin_write_rejected(api):
    client, _engine = api
    await create_session(client)
    r = await client.post("/api/v1/dialogue", json=dialogue_payload("rain", "你好", "csrf-0001"),
                          headers={"Origin": "https://evil.example.com"})
    assert r.status_code == 403
    assert r.json()["error"]["code"] == "ORIGIN_NOT_ALLOWED"


@pytest.mark.asyncio
async def test_validation_errors(api):
    client, _engine = api
    await create_session(client)
    r = await client.post("/api/v1/dialogue", json={"request_id": "x", "npc_id": "zero", "message": ""})
    assert r.status_code == 422
    assert r.json()["error"]["code"] == "INVALID_REQUEST"
    r = await client.post("/api/v1/dialogue", json=dialogue_payload("nobody", "你好", "valid-0001"))
    assert r.status_code == 404
    r = await client.post("/api/v1/dialogue", json=dialogue_payload("zero", "啊" * 400, "valid-0002"))
    assert r.status_code == 400
    assert r.json()["error"]["code"] == "MESSAGE_TOO_LONG"
