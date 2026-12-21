"""Agent 对话、人格差异、输出校验、超时降级与预算控制测试。"""
from __future__ import annotations

import asyncio
import time

import pytest

from app.agents.dialogue import validate_dialogue_output
from app.agents.helloagents_adapter import HELLOAGENTS_INSTALLED, LLMResult
from app.services.llm_service import LLMService, get_llm_service
from app.config import Settings
from tests.conftest import create_session, dialogue_payload


@pytest.mark.asyncio
async def test_dialogue_mock(api):
    """不同 NPC 对同一问题应体现明显不同的人格。"""
    client, _engine = api
    await create_session(client)
    replies = {}
    for i, npc in enumerate(["zero", "rain", "m07"]):
        r = await client.post("/api/v1/dialogue", json=dialogue_payload(npc, "你今天过得怎么样？", f"persona-000{i}"))
        assert r.status_code == 200
        d = r.json()["data"]
        assert d["source"] == "demo"
        assert d["npc_id"] == npc
        assert len(d["reply"]) <= 120
        replies[npc] = d["reply"]
    assert len(set(replies.values())) == 3
    # 林零：理性 / 工作；小雨：温柔 / 感性；M-07：机器人视角
    assert any(k in replies["zero"] for k in ("模型", "工作", "累", "顺利"))
    assert any(k in replies["rain"] for k in ("云", "橘子", "咖啡", "心情", "开心"))
    assert any(k in replies["m07"] for k in ("运行", "电量", "系统", "任务", "人类"))
    # 四个不同人格也都不同
    extra = {}
    for i, npc in enumerate(["chen", "summer", "echo", "pixel"]):
        r = await client.post("/api/v1/dialogue", json=dialogue_payload(npc, "你今天过得怎么样？", f"persona-100{i}"))
        extra[npc] = r.json()["data"]["reply"]
    assert len(set(list(replies.values()) + list(extra.values()))) == 7


@pytest.mark.asyncio
async def test_dialogue_memory_and_gift_via_chat(api):
    client, _engine = api
    await create_session(client)
    r = await client.post("/api/v1/dialogue", json=dialogue_payload("summer", "我叫阿岚，我最喜欢喝拿铁。", "chat-0001"))
    d = r.json()["data"]
    assert d["memory_saved"] is True
    r = await client.post("/api/v1/dialogue", json=dialogue_payload("summer", "你还记得我喜欢喝什么吗？", "chat-0002"))
    assert "拿铁" in r.json()["data"]["reply"]
    r = await client.post("/api/v1/dialogue", json=dialogue_payload("summer", "你还记得我叫什么吗？", "chat-0003"))
    assert "阿岚" in r.json()["data"]["reply"]
    # 赠礼类对话
    r = await client.post("/api/v1/dialogue", json=dialogue_payload("rain", "请你喝拿铁", "chat-0004"))
    d = r.json()["data"]
    assert d["memory_saved"] is True
    assert d["changes"]["affection"] >= 3
    # 不友好对话降低好感
    r = await client.post("/api/v1/dialogue", json=dialogue_payload("echo", "讨厌你，闭嘴", "chat-0005"))
    assert r.json()["data"]["changes"]["affection"] < 0
    # 对话历史
    hist = (await client.get("/api/v1/dialogue/summer")).json()["data"]["messages"]
    assert [m["role"] for m in hist[:4]] == ["user", "assistant", "user", "assistant"]
    assert hist[0]["content"] == "我叫阿岚，我最喜欢喝拿铁。"


def test_validate_dialogue_output():
    ch = {"speech": {"max_characters": 100}}
    good = '{"reply":"嗯，我记得。","emotion":"happy","memory_candidate":{"content":"玩家喜欢黑咖啡。","importance":7},"relationship_signal":"friendly","suggested_action":null}'
    parsed = validate_dialogue_output(good, ch)
    assert parsed["reply"] == "嗯，我记得。"
    assert parsed["emotion"] == "happy"
    assert parsed["memory_candidate"] == {"content": "玩家喜欢黑咖啡。", "importance": 7}
    assert parsed["relationship_signal"] == "friendly"
    # 带代码块围栏
    fenced = "```json\n" + good + "\n```"
    assert validate_dialogue_output(fenced, ch)["reply"] == "嗯，我记得。"
    # 非法枚举被纠正、非法动作被丢弃
    bad_fields = '{"reply":"测试","emotion":"hacked","relationship_signal":"love_forever","suggested_action":"delete_database"}'
    p = validate_dialogue_output(bad_fields, ch)
    assert p["emotion"] == "neutral" and p["relationship_signal"] == "neutral" and p["suggested_action"] is None
    # 非 JSON / 空回复被拒绝
    assert validate_dialogue_output("我不是JSON", ch) is None
    assert validate_dialogue_output('{"reply":""}', ch) is None
    assert validate_dialogue_output('{"reply":123}', ch) is None
    # 记忆内容过短被忽略
    p = validate_dialogue_output('{"reply":"好","memory_candidate":{"content":"","importance":99}}', ch)
    assert p["memory_candidate"] is None


def test_prompt_history_wraps_assistant_turns_as_json():
    """历史 assistant 消息必须回填为 JSON：否则模型（实测 DeepSeek）会在多轮后改用纯文本而不再输出 JSON。"""
    import json
    from types import SimpleNamespace

    from app.agents.dialogue import DialogueService

    ch = {"name": "林零", "english_name": "Zero", "age": 25, "occupation": "AI工程师", "traits": ["理性"],
          "likes": ["黑咖啡"], "dislikes": [], "goals": [], "personality": {"openness": 85},
          "speech": {"style": "简短", "max_characters": 100}}
    rel = SimpleNamespace(affection=30, trust=20, familiarity=10)
    perception = {"day": 1, "time": "18:30", "period": "傍晚", "weather": "clear", "weather_label": "晴",
                  "scene_name": "科技公司", "spot_name": "工位", "action_label": "工作", "energy": 70,
                  "hunger": 40, "stress": 45, "emotion": "neutral", "emotion_label": "平静",
                  "nearby_npcs": [], "active_event": None}
    recent = [{"role": "user", "content": "你好"},
              {"role": "assistant", "content": "嗯，有事吗？"},
              {"role": "user", "content": "在忙什么？"},
              {"role": "assistant", "content": "调模型。"}]
    msgs = DialogueService()._build_prompt(ch, perception, rel, [], recent, "还记得我吗？")
    assert msgs[0]["role"] == "system" and "林零" in msgs[0]["content"]
    assert msgs[1] == {"role": "user", "content": "你好"}
    assert msgs[2]["role"] == "assistant"
    assert json.loads(msgs[2]["content"]) == {"reply": "嗯，有事吗？"}
    assert json.loads(msgs[4]["content"]) == {"reply": "调模型。"}
    assert msgs[-1] == {"role": "user", "content": "还记得我吗？"}


@pytest.mark.asyncio
async def test_dialogue_llm_path_and_invalid_output_fallback(api):
    """使用桩适配器验证真实 LLM 路径：合法输出标记 llm，非法输出降级为 demo。"""
    client, _engine = api
    await create_session(client)
    llm = get_llm_service()
    s = llm.settings
    s.llm_enabled, s.llm_api_key, s.llm_base_url, s.llm_model = True, "test-key", "http://stub.invalid/v1", "stub-model"
    llm.budget.reset()
    calls = {"n": 0}

    async def fake_chat(messages, max_tokens=None, temperature=None):
        calls["n"] += 1
        assert messages[0]["role"] == "system"
        assert "林零" in messages[0]["content"]
        assert messages[-1]["content"] == "你今天过得怎么样？"
        content = '{"reply":"模型刚跑完一轮，还行。","emotion":"calm","memory_candidate":null,"relationship_signal":"friendly","suggested_action":null}'
        return LLMResult(content=content, model="stub-model", input_tokens=120, output_tokens=24, latency_ms=5)

    llm.adapter.chat = fake_chat
    r = await client.post("/api/v1/dialogue", json=dialogue_payload("zero", "你今天过得怎么样？", "llm-0001"))
    d = r.json()["data"]
    assert d["source"] == "llm"
    assert d["reply"] == "模型刚跑完一轮，还行。"
    assert d["degraded"] is False
    assert calls["n"] == 1

    async def bad_chat(messages, max_tokens=None, temperature=None):
        return LLMResult(content="这不是 JSON", model="stub-model", input_tokens=100, output_tokens=10, latency_ms=5)

    llm.adapter.chat = bad_chat
    r = await client.post("/api/v1/dialogue", json=dialogue_payload("zero", "你好", "llm-0002"))
    d = r.json()["data"]
    assert d["source"] == "demo"
    assert d["degraded"] is True
    assert d["reply"]
    # 用量已记录（合法调用与非法输出调用都计入）
    usage = await llm.usage_summary()
    assert usage["requests"] >= 2
    assert usage["input_tokens"] > 0
    assert usage["price_configured"] is False and usage["estimated_cost"] is None
    # 恢复
    s.llm_enabled, s.llm_api_key, s.llm_base_url, s.llm_model = False, "", "", ""
    from app.services.llm_service import reset_llm_service
    reset_llm_service()


@pytest.mark.asyncio
async def test_dialogue_timeout_fallback(api):
    """模型请求超时：20 秒内降级（测试中 1 秒超时），游戏不崩溃并返回 demo 回复。"""
    client, _engine = api
    await create_session(client)
    llm = get_llm_service()
    s = llm.settings
    s.llm_enabled, s.llm_api_key, s.llm_base_url, s.llm_model = True, "test-key", "http://stub.invalid/v1", "stub-model"
    s.llm_timeout_seconds = 1
    llm.budget.reset()

    async def slow_chat(messages, max_tokens=None, temperature=None):
        await asyncio.sleep(5)
        return LLMResult(content="太迟了", model="stub-model")

    llm.adapter.chat = slow_chat
    t0 = time.perf_counter()
    r = await client.post("/api/v1/dialogue", json=dialogue_payload("rain", "你好呀", "timeout-0001"))
    elapsed = time.perf_counter() - t0
    assert r.status_code == 200
    d = r.json()["data"]
    assert d["source"] == "demo"
    assert d["degraded"] is True
    assert d["reply"]
    # 2 次尝试 × 1 秒超时
    assert elapsed < 6
    # 失败调用同样计入统计
    usage = await llm.usage_summary()
    assert usage["requests"] >= 2
    s.llm_enabled, s.llm_api_key, s.llm_base_url, s.llm_model = False, "", "", ""
    s.llm_timeout_seconds = 20
    from app.services.llm_service import reset_llm_service
    reset_llm_service()


@pytest.mark.asyncio
async def test_daily_budget(api):
    """全站每日预算：超出后不再调用模型；并发预留不会超额。"""
    _client, _engine = api
    llm = get_llm_service()
    s = llm.settings
    s.llm_enabled, s.llm_api_key, s.llm_base_url, s.llm_model = True, "test-key", "http://stub.invalid/v1", "stub-model"
    s.llm_daily_request_limit = 1
    llm.budget.reset()
    calls = {"n": 0}

    async def fake_chat(messages, max_tokens=None, temperature=None):
        calls["n"] += 1
        await asyncio.sleep(0.05)
        return LLMResult(content="ok", model="stub-model", input_tokens=10, output_tokens=5, latency_ms=3)

    llm.adapter.chat = fake_chat
    # 并发发起 5 个请求：只能有 1 个真正调用模型
    results = await asyncio.gather(*[llm.generate([{"role": "user", "content": "hi"}], call_type="test") for _ in range(5)])
    assert calls["n"] == 1
    assert sum(1 for r in results if r is not None) == 1
    # 预算耗尽后直接返回 None
    assert await llm.generate([{"role": "user", "content": "hi again"}], call_type="test") is None
    assert calls["n"] == 1
    usage = await llm.usage_summary()
    assert usage["requests"] == 1 and usage["limits"]["requests"] == 1
    # token 预算限制
    s.llm_daily_request_limit = 100
    s.llm_daily_input_token_limit = 5
    llm.budget.reset()
    assert await llm.generate([{"role": "user", "content": "这是一段很长的输入内容，用来超过输入 token 限额"}], call_type="test") is None
    # 恢复
    s.llm_enabled, s.llm_api_key, s.llm_base_url, s.llm_model = False, "", "", ""
    s.llm_daily_request_limit, s.llm_daily_input_token_limit = 300, 400000
    from app.services.llm_service import reset_llm_service
    reset_llm_service()


def test_helloagents_sdk_present():
    """项目使用真实安装的 hello-agents SDK（而非虚构接口）。"""
    assert HELLOAGENTS_INSTALLED is True
    from hello_agents import HelloAgentsLLM  # noqa: F401
    from app.agents.helloagents_adapter import HELLOAGENTS_VERSION
    assert HELLOAGENTS_VERSION and HELLOAGENTS_VERSION != "unknown"
