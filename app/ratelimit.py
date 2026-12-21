"""Sliding-window limit on writes per client, stored in the database so restarts keep it."""
import time

from sqlalchemy import delete, func, insert, select

from .database import rate_hits as hits


class RateLimiter:
    def __init__(self, engine, limit: int, window: float = 60, clock=time.time):
        self.engine, self.limit, self.window, self.clock = engine, limit, window, clock

    def retry_after(self, key: str) -> int:
        """Record a request. 0 means allowed, otherwise seconds to wait."""
        now = self.clock()
        with self.engine.connect() as conn:
            # Deleting first takes SQLite's write lock, so concurrent requests queue here.
            conn.execute(delete(hits).where(hits.c.at <= now - self.window))
            count, oldest = conn.execute(
                select(func.count(), func.min(hits.c.at)).where(hits.c.client == key)).one()
            wait = 0
            if count >= self.limit:
                wait = int(self.window - (now - oldest)) + 1
            else:
                conn.execute(insert(hits).values(client=key, at=now))
            conn.commit()
        return wait
