from fastapi.testclient import TestClient

from backend.api import routes
from backend.api.rate_limit import SlidingWindowLimiter, ask_limiter
from backend.config import Settings
from backend.main import create_app


def test_sliding_window_limiter_enforces_limit_and_isolates_keys():
    limiter = SlidingWindowLimiter()
    limiter.check("1.1.1.1", max_requests=2, window_seconds=60)
    limiter.check("1.1.1.1", max_requests=2, window_seconds=60)
    limiter.check("2.2.2.2", max_requests=2, window_seconds=60)

    try:
        limiter.check("1.1.1.1", max_requests=2, window_seconds=60)
        assert False, "Expected HTTPException 429"
    except Exception as exc:
        assert exc.status_code == 429
        assert "Retry-After" in exc.headers


def test_sliding_window_limiter_disabled_when_non_positive():
    limiter = SlidingWindowLimiter()
    for _ in range(20):
        limiter.check("1.1.1.1", max_requests=0, window_seconds=60)


def test_ask_endpoint_returns_429_when_rate_limit_exceeded(monkeypatch):
    ask_limiter.reset()
    monkeypatch.setattr(
        routes,
        "get_settings",
        lambda: Settings(_env_file=None, rate_limit_requests=2, rate_limit_window_seconds=60, max_concurrent_runs=4),
    )
    monkeypatch.setattr(
        routes,
        "stream_run",
        lambda q: iter([{"type": "final", "answer": "ok", "sources": [], "path": ["retrieve"]}]),
    )

    client = TestClient(create_app())
    headers = {"x-forwarded-for": "203.0.113.10"}

    assert client.get("/api/ask", params={"question": "q1"}, headers=headers).status_code == 200
    assert client.get("/api/ask", params={"question": "q2"}, headers=headers).status_code == 200

    blocked = client.get("/api/ask", params={"question": "q3"}, headers=headers)
    assert blocked.status_code == 429
    assert "Retry-After" in blocked.headers

    # A different client IP still succeeds
    other = client.get("/api/ask", params={"question": "q4"}, headers={"x-forwarded-for": "203.0.113.11"})
    assert other.status_code == 200
    ask_limiter.reset()


def test_ask_endpoint_enforces_max_concurrent_runs(monkeypatch):
    ask_limiter.reset()
    monkeypatch.setattr(
        routes,
        "get_settings",
        lambda: Settings(_env_file=None, rate_limit_requests=0, max_concurrent_runs=1),
    )
    monkeypatch.setattr(routes, "_active_runs", 1)

    client = TestClient(create_app())
    resp = client.get("/api/ask", params={"question": "q1"})
    assert resp.status_code == 429
    assert "busy" in resp.json()["detail"].lower()
    monkeypatch.setattr(routes, "_active_runs", 0)
