"""Rate limiter tests."""

from app.core.governance import SlidingWindowRateLimiter


def test_limit_blocks_and_idle_clients_are_forgotten(monkeypatch):
    clock = [1000.0]
    monkeypatch.setattr("app.core.governance.time.time", lambda: clock[0])
    limiter = SlidingWindowRateLimiter(default_limit=2, window_seconds=60)

    assert limiter.check_rate_limit("1.2.3.4")[0]
    assert limiter.check_rate_limit("1.2.3.4")[0]
    assert not limiter.check_rate_limit("1.2.3.4")[0]

    # After a full window both the old requests and the idle client are gone
    clock[0] += 61
    assert limiter.check_rate_limit("5.6.7.8")[0]
    assert list(limiter._history) == ["5.6.7.8"]
