"""HelloAgents 适配层。

优先使用真实安装的 hello-agents 包（HelloAgentsLLM.invoke）调用 OpenAI 兼容接口；
若 SDK 不可用，则退化为直接 HTTP 调用同一 OpenAI 兼容接口。
业务层只依赖 LLMResult，不直接依赖 SDK 细节。
"""
from __future__ import annotations

import asyncio
import logging
import time
from dataclasses import dataclass, field

import httpx

from app.config import Settings

logger = logging.getLogger(__name__)

try:  # 真实 SDK 探测，不伪造接口
    import hello_agents as _hello_agents  # type: ignore
    from hello_agents import HelloAgentsLLM as _HelloAgentsLLM  # type: ignore

    HELLOAGENTS_VERSION = getattr(_hello_agents, "__version__", None) or getattr(
        __import__("hello_agents.version", fromlist=["version"]), "version", "unknown")
    HELLOAGENTS_INSTALLED = True
except Exception as exc:  # pragma: no cover - 环境未安装时走 HTTP 降级
    _HelloAgentsLLM = None
    HELLOAGENTS_INSTALLED = False
    HELLOAGENTS_VERSION = None
    logger.info("hello-agents SDK 不可用，将使用 OpenAI 兼容 HTTP 直连: %s", exc)


@dataclass
class LLMResult:
    content: str
    model: str
    input_tokens: int = 0
    output_tokens: int = 0
    latency_ms: int = 0
    provider: str = "helloagents"
    raw_usage: dict = field(default_factory=dict)


class HelloAgentsAdapter:
    """把 HelloAgents 的真实接口封装为异步 chat 调用。"""

    def __init__(self, settings: Settings):
        self.settings = settings
        self._sdk_llm = None
        self._sdk_init_failed = False
        # JSON 模式（response_format={"type": "json_object"}）：让 OpenAI 兼容服务直接返回合法 JSON。
        # 若服务端不支持（返回 400/422 等）会自动关闭并重试一次，不影响普通调用。
        self._json_mode = True

    @property
    def sdk_available(self) -> bool:
        return HELLOAGENTS_INSTALLED

    def _get_sdk_llm(self):
        if self._sdk_init_failed or not HELLOAGENTS_INSTALLED:
            return None
        if self._sdk_llm is None:
            try:
                self._sdk_llm = _HelloAgentsLLM(
                    model=self.settings.llm_model,
                    api_key=self.settings.llm_api_key,
                    base_url=self.settings.llm_base_url,
                    temperature=self.settings.llm_temperature,
                    max_tokens=self.settings.llm_max_tokens,
                    timeout=self.settings.llm_timeout_seconds,
                )
            except Exception as exc:
                logger.warning("HelloAgentsLLM 初始化失败，改用 HTTP 直连: %s", exc)
                self._sdk_init_failed = True
                return None
        return self._sdk_llm

    def _invoke_sdk_sync(self, messages: list[dict], max_tokens: int | None) -> LLMResult:
        llm = self._get_sdk_llm()
        if llm is None:
            raise RuntimeError("sdk unavailable")
        t0 = time.perf_counter()
        call_kwargs: dict = {"max_tokens": max_tokens or self.settings.llm_max_tokens}
        if self._json_mode:
            call_kwargs["response_format"] = {"type": "json_object"}
        try:
            resp = llm.invoke(messages, **call_kwargs)
        except Exception:
            if not self._json_mode:
                raise
            # 服务端不支持 JSON 模式：关闭后重试一次
            self._json_mode = False
            logger.info("模型服务不支持 JSON 模式，已关闭并改用普通输出")
            call_kwargs.pop("response_format", None)
            resp = llm.invoke(messages, **call_kwargs)
        latency = int((time.perf_counter() - t0) * 1000)
        usage = dict(getattr(resp, "usage", {}) or {})
        return LLMResult(
            content=str(getattr(resp, "content", "") or ""),
            model=str(getattr(resp, "model", "") or self.settings.llm_model),
            input_tokens=int(usage.get("prompt_tokens", usage.get("input_tokens", 0)) or 0),
            output_tokens=int(usage.get("completion_tokens", usage.get("output_tokens", 0)) or 0),
            latency_ms=int(getattr(resp, "latency_ms", 0) or latency),
            provider="helloagents",
            raw_usage=usage,
        )

    async def _invoke_http(self, messages: list[dict], max_tokens: int | None, temperature: float | None) -> LLMResult:
        url = self.settings.llm_base_url.rstrip("/") + "/chat/completions"
        payload = {
            "model": self.settings.llm_model,
            "messages": messages,
            "temperature": self.settings.llm_temperature if temperature is None else temperature,
            "max_tokens": max_tokens or self.settings.llm_max_tokens,
        }
        if self._json_mode:
            payload["response_format"] = {"type": "json_object"}
        headers = {"Authorization": f"Bearer {self.settings.llm_api_key}", "Content-Type": "application/json"}
        t0 = time.perf_counter()
        async with httpx.AsyncClient(timeout=self.settings.llm_timeout_seconds) as client:
            r = await client.post(url, json=payload, headers=headers)
            if r.status_code in (400, 404, 422) and "response_format" in payload:
                # 服务端不支持 JSON 模式：关闭后重试一次
                self._json_mode = False
                logger.info("模型服务不支持 JSON 模式，已关闭并改用普通输出")
                payload.pop("response_format", None)
                r = await client.post(url, json=payload, headers=headers)
            r.raise_for_status()
            data = r.json()
        latency = int((time.perf_counter() - t0) * 1000)
        usage = data.get("usage") or {}
        choice = (data.get("choices") or [{}])[0]
        content = (choice.get("message") or {}).get("content", "")
        return LLMResult(
            content=str(content or ""),
            model=str(data.get("model") or self.settings.llm_model),
            input_tokens=int(usage.get("prompt_tokens", 0) or 0),
            output_tokens=int(usage.get("completion_tokens", 0) or 0),
            latency_ms=latency, provider="openai_http", raw_usage=usage,
        )

    async def chat(self, messages: list[dict], max_tokens: int | None = None,
                   temperature: float | None = None) -> LLMResult:
        """调用真实模型：优先 HelloAgents SDK（线程池执行），失败则 HTTP 直连。"""
        if not self.settings.llm_ready:
            raise RuntimeError("LLM 未启用或缺少配置")
        last_exc: Exception | None = None
        if HELLOAGENTS_INSTALLED:
            try:
                return await asyncio.to_thread(self._invoke_sdk_sync, messages, max_tokens)
            except Exception as exc:
                last_exc = exc
                logger.warning("HelloAgents SDK 调用失败，尝试 HTTP 直连: %s", type(exc).__name__)
        try:
            return await self._invoke_http(messages, max_tokens, temperature)
        except Exception:
            if last_exc is not None:
                raise last_exc
            raise
