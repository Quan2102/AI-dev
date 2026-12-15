import pytest

from app.core.errors import AppError
from app.core.rate_limit import RateLimiter


def test_requests_are_allowed_again_after_the_window():
    now = [0.0]
    limiter = RateLimiter(2, 60, clock=lambda: now[0])
    limiter.check("a")
    now[0] = 10
    limiter.check("a")
    limiter.check("b")
    with pytest.raises(AppError) as caught:
        limiter.check("a")
    assert caught.value.retry_after == 50
    now[0] = 60
    limiter.check("a")
