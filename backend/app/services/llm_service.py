"""大模型调用服务：并发控制、超时、全站预算预留与用量统计。"""
from __future__ import annotations

import asyncio
import logging
import time

from app.agents.helloagents_adapter import HelloAgentsAdapter, LLMResult
from app.config import Settings, get_settings
from app.database import repositories as repo
from app.database.connection import get_session_factory

logger = logging.getLogger(__name__)


class BudgetExceeded(Exception):
    def __init__(self, reason: str):
        super().__init__(reason)
        self.reason = reason


def estimate_tokens(text: str) -> int:
    """粗略估算 token：中文约 1 字 ≈ 1 token，英文约 4 字符 ≈ 1 token。"""
    if not text:
        return 0
    cjk = sum(1 for ch in text if "\u4e00" <= ch <= "\u9fff")
    other = len(text) - cjk
    return int(cjk + other / 4) + 1


class BudgetManager:
    """全站每日预算：检查 + 预留 + 结算。并发安全（单进程 asyncio.Lock）。"""

    def __init__(self):
        self._lock = asyncio.Lock()
        self._reserved_requests = 0
        self._reserved_input = 0
        self._reserved_output = 0
        self._cached_day = None
        self._cache: dict | None = None

    def reset(self) -> None:
        self._reserved_requests = 0
        self._reserved_input = 0
        self._reserved_output = 0
        self._cached_day = None
        self._cache = None

    async def _totals(self) -> dict:
        from datetime import datetime, timezone
        today = datetime.now(timezone.utc).date()
        if self._cached_day == today and self._cache is not None:
            return self._cache
        factory = get_session_factory()
        async with factory() as db:
            totals = await repo.daily_usage_totals(db)
        self._cached_day = today
        self._cache = totals
        return totals

    async def reserve(self, settings: Settings, input_est: int, output_est: int) -> tuple[int, int, int]:
        async with self._lock:
            totals = await self._totals()
            used_req = totals["requests"] + self._reserved_requests
            used_in = totals["input_tokens"] + self._reserved_input
            used_out = totals["output_tokens"] + self._reserved_output
            if used_req + 1 > settings.llm_daily_request_limit:
                raise BudgetExceeded("daily_request_limit")
            if used_in + input_est > settings.llm_daily_input_token_limit:
                raise BudgetExceeded("daily_input_token_limit")
            if used_out + output_est > settings.llm_daily_output_token_limit:
                raise BudgetExceeded("daily_output_token_limit")
            self._reserved_requests += 1
            self._reserved_input += input_est
            self._reserved_output += output_est
            # 缓存失效，保证下次读取数据库最新值
            self._cache = None
            return input_est, output_est, 1

    async def settle(self, reservation: tuple[int, int, int], actual_in: int, actual_out: int) -> None:
        async with self._lock:
            self._reserved_requests = max(0, self._reserved_requests - reservation[2])
            self._reserved_input = max(0, self._reserved_input - reservation[0])
            self._reserved_output = max(0, self._reserved_output - reservation[1])
            self._cache = None


class LLMService:
    def __init__(self, settings: Settings | None = None):
        self.settings = settings or get_settings()
        self.adapter = HelloAgentsAdapter(self.settings)
        self.semaphore = asyncio.Semaphore(max(1, self.settings.llm_max_concurrency))
        self.budget = BudgetManager()

    @property
    def enabled(self) -> bool:
        return self.settings.llm_ready

    async def generate(self, messages: list[dict], *, call_type: str = "dialogue", session_id: str | None = None,
                       max_tokens: int | None = None) -> LLMResult | None:
        """调用真实大模型；预算不足/超时/失败返回 None，由调用方降级。"""
        if not self.enabled:
            return None
        settings = self.settings
        out_est = max_tokens or settings.llm_max_tokens
        in_est = sum(estimate_tokens(m.get("content", "")) for m in messages) + 16
        try:
            reservation = await self.budget.reserve(settings, in_est, out_est)
        except BudgetExceeded as exc:
            logger.info("LLM 预算不足，降级处理: %s", exc.reason)
            return None

        attempts = 0
        max_attempts = 2  # 首次 + 1 次自动重试（均计入统计）
        result: LLMResult | None = None
        try:
            async with self.semaphore:
                while attempts < max_attempts:
                    attempts += 1
                    t0 = time.perf_counter()
                    try:
                        res = await asyncio.wait_for(
                            self.adapter.chat(messages, max_tokens=out_est),
                            timeout=float(settings.llm_timeout_seconds),
                        )
                        latency = int((time.perf_counter() - t0) * 1000)
                        if not res.input_tokens:
                            res.input_tokens = in_est
                        if not res.output_tokens:
                            res.output_tokens = estimate_tokens(res.content)
                        res.latency_ms = res.latency_ms or latency
                        await self._record(res, call_type, session_id, success=True, fallback=False)
                        result = res
                        break
                    except Exception as exc:
                        latency = int((time.perf_counter() - t0) * 1000)
                        logger.warning("LLM 调用失败(%s, 第%d次): %s", call_type, attempts, type(exc).__name__)
                        await self._record_raw(model=settings.llm_model, call_type=call_type, session_id=session_id,
                                               input_tokens=in_est, output_tokens=0, latency_ms=latency,
                                               success=False, fallback=True)
                        if attempts >= max_attempts:
                            break
        finally:
            await self.budget.settle(reservation, result.input_tokens if result else 0, result.output_tokens if result else 0)
        return result

    async def _record(self, res: LLMResult, call_type: str, session_id: str | None, success: bool, fallback: bool) -> None:
        await self._record_raw(model=res.model, call_type=call_type, session_id=session_id,
                               input_tokens=res.input_tokens, output_tokens=res.output_tokens,
                               latency_ms=res.latency_ms, success=success, fallback=fallback)

    async def _record_raw(self, **kwargs) -> None:
        try:
            factory = get_session_factory()
            async with factory() as db:
                if "fallback" in kwargs:
                    kwargs["used_fallback"] = kwargs.pop("fallback")
                await repo.add_llm_usage(db, **kwargs)
                await db.commit()
        except Exception as exc:  # 统计失败不影响主流程
            logger.warning("记录模型用量失败: %s", type(exc).__name__)

    async def usage_summary(self) -> dict:
        factory = get_session_factory()
        async with factory() as db:
            totals = await repo.daily_usage_totals(db)
        s = self.settings
        cost = None
        if s.llm_input_price_per_million is not None and s.llm_output_price_per_million is not None:
            cost = round(totals["input_tokens"] / 1_000_000 * s.llm_input_price_per_million
                         + totals["output_tokens"] / 1_000_000 * s.llm_output_price_per_million, 4)
        return {
            **totals,
            "limits": {"requests": s.llm_daily_request_limit, "input_tokens": s.llm_daily_input_token_limit,
                       "output_tokens": s.llm_daily_output_token_limit},
            "estimated_cost": cost,
            "price_configured": cost is not None,
        }


_llm_service: LLMService | None = None


def get_llm_service() -> LLMService:
    global _llm_service
    if _llm_service is None:
        _llm_service = LLMService()
    return _llm_service


def reset_llm_service() -> None:
    global _llm_service
    _llm_service = None
