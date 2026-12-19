"""In-memory sliding-window rate limiter (D034). One window per client address and bucket; per process only.

Buckets: `login` (sign-in attempts), `heavy` (endpoints that score or store samples) and `api` (everything else).
Static files and the health check are exempt. Proxy headers are not trusted, so the client is the socket address."""
from __future__ import annotations

import math
import threading
import time
from collections import deque
from collections.abc import Callable, Mapping

LOGIN = {("POST", "/api/auth/login"), ("POST", "/auth/login")}
HEAVY = {("POST", "/predict"), ("POST", "/batch"), ("POST", "/review"), ("POST", "/queue"),
         ("POST", "/longitudinal-example"), ("POST", "/api/lab/samples"), ("POST", "/lab/upload")}


def classify(method: str, path: str) -> str | None:
    """Bucket for a request, or None when it is exempt."""
    if path.startswith("/static/") or path == "/health":
        return None
    if (method, path) in LOGIN:
        return "login"
    if (method, path) in HEAVY:
        return "heavy"
    return "api"


class RateLimiter:
    def __init__(self, limits: Mapping[str, int], window: float = 60.0, enabled: bool = True,
                 clock: Callable[[], float] = time.monotonic) -> None:
        self.limits, self.window, self.enabled, self.clock = dict(limits), window, enabled, clock
        self._hits: dict[tuple[str, str], deque[float]] = {}
        self._logged: dict[tuple[str, str], float] = {}
        self._lock = threading.Lock()
        self._calls = 0

    def hit(self, client: str, bucket: str) -> tuple[bool, int]:
        """Count one request. Returns (allowed, seconds to wait when refused)."""
        limit = self.limits.get(bucket)
        if not self.enabled or limit is None:
            return True, 0
        now = self.clock()
        with self._lock:
            queue = self._hits.setdefault((client, bucket), deque())
            while queue and queue[0] <= now - self.window:
                queue.popleft()
            if len(queue) >= limit:
                return False, max(1, math.ceil(queue[0] + self.window - now))
            queue.append(now)
            self._calls += 1
            if self._calls % 1000 == 0:
                self._prune(now)
            return True, 0

    def first_refusal_this_window(self, client: str, bucket: str) -> bool:
        """True once per client and bucket per window, so an audit log is not flooded by a retrying client."""
        now = self.clock()
        with self._lock:
            last = self._logged.get((client, bucket))
            if last is not None and now - last < self.window:
                return False
            self._logged[(client, bucket)] = now
            return True

    def _prune(self, now: float) -> None:
        for key in [k for k, q in self._hits.items() if not q or q[-1] <= now - self.window]:
            del self._hits[key]
        for key in [k for k, t in self._logged.items() if now - t >= self.window]:
            del self._logged[key]

    def reset(self) -> None:
        with self._lock:
            self._hits.clear()
            self._logged.clear()
