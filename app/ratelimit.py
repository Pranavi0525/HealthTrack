"""Sliding-window limit on writes, per client address (in memory, single process)."""
import time
from collections import defaultdict, deque


class RateLimiter:
    def __init__(self, limit: int, window: float = 60, clock=time.monotonic):
        self.limit, self.window, self.clock = limit, window, clock
        self.hits: dict[str, deque] = defaultdict(deque)

    def retry_after(self, key: str) -> int:
        """Record a request. 0 means allowed, otherwise seconds to wait."""
        now, hits = self.clock(), self.hits[key]
        while hits and now - hits[0] >= self.window:
            hits.popleft()
        if len(hits) >= self.limit:
            return int(self.window - (now - hits[0])) + 1
        hits.append(now)
        return 0
