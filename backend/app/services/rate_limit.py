"""进程内滑动窗口限流：会话每分钟/每小时、IP 每分钟。"""
from __future__ import annotations

import time
from collections import defaultdict, deque


class RateLimiter:
    def __init__(self) -> None:
        self._events: dict[str, deque[float]] = defaultdict(deque)

    def _prune(self, key: str, window: float, now: float) -> deque[float]:
        q = self._events[key]
        while q and q[0] <= now - window:
            q.popleft()
        return q

    def check(self, key: str, limit: int, window: float) -> tuple[bool, int]:
        """检查是否允许（不记录）。返回 (allowed, retry_after_seconds)。"""
        now = time.monotonic()
        q = self._prune(key, window, now)
        if len(q) >= limit:
            retry = max(1, int(window - (now - q[0])) + 1)
            return False, retry
        return True, 0

    def add(self, key: str, window: float) -> None:
        now = time.monotonic()
        self._events[key].append(now)

    def reset(self) -> None:
        self._events.clear()


rate_limiter = RateLimiter()
