"""Lightweight, thread-safe in-memory IP rate limiter for public API protection."""
from collections import defaultdict, deque
from threading import Lock
import time

from fastapi import HTTPException, Request


class SlidingWindowLimiter:
    """Per-client sliding-window request limiter."""

    def __init__(self) -> None:
        self._hits: dict[str, deque[float]] = defaultdict(deque)
        self._lock = Lock()

    def reset(self) -> None:
        with self._lock:
            self._hits.clear()

    def check(self, key: str, max_requests: int, window_seconds: int) -> None:
        if max_requests <= 0 or window_seconds <= 0:
            return

        now = time.monotonic()
        cutoff = now - window_seconds
        with self._lock:
            bucket = self._hits[key]
            while bucket and bucket[0] <= cutoff:
                bucket.popleft()
            if len(bucket) >= max_requests:
                retry_after = max(1, int(bucket[0] + window_seconds - now) + 1)
                raise HTTPException(
                    status_code=429,
                    detail=f"Rate limit exceeded ({max_requests} requests per {window_seconds}s). Try again shortly.",
                    headers={"Retry-After": str(retry_after)},
                )
            bucket.append(now)


def client_ip(request: Request) -> str:
    """Extract client IP safely when running behind a reverse proxy (Render/Nginx)."""
    forwarded = request.headers.get("x-forwarded-for", "")
    if forwarded:
        first = forwarded.split(",")[0].strip()
        if first:
            return first
    return request.client.host if request.client else "unknown"


ask_limiter = SlidingWindowLimiter()
