"""In-process sliding-window limiter. Enough for one API process; not shared between hosts."""

import math
import threading
import time
from collections import deque
from collections.abc import Callable

from app.core.errors import AppError


class RateLimiter:
    MAX_KEYS = 10_000

    def __init__(
        self, limit: int, window_seconds: float, clock: Callable[[], float] = time.monotonic
    ) -> None:
        self._limit = limit
        self._window = window_seconds
        self._clock = clock
        self._hits: dict[str, deque[float]] = {}
        self._lock = threading.Lock()

    def check(self, key: str) -> None:
        now = self._clock()
        with self._lock:
            if len(self._hits) >= self.MAX_KEYS:
                self._hits = {
                    name: hits for name, hits in self._hits.items() if hits[-1] > now - self._window
                }
            hits = self._hits.setdefault(key, deque())
            while hits and hits[0] <= now - self._window:
                hits.popleft()
            if len(hits) >= self._limit:
                wait = max(1, math.ceil(hits[0] + self._window - now))
                raise AppError(429, "rate_limited", "Too many requests", retry_after=wait)
            hits.append(now)
