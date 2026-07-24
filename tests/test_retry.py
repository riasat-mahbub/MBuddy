"""Tests for the RateLimiter and retry modules."""

import asyncio
import time

import pytest

from ingestion.retry import RateLimiter


@pytest.mark.asyncio
async def test_rate_limiter_spaces_concurrent_requests():
    """Even concurrent requests are spaced evenly, not burst."""

    # 120 per minute = 1 request every 0.5 seconds
    limiter = RateLimiter(rate_per_minute=120)

    times = []

    async def record():
        await limiter.wait()
        times.append(time.monotonic())

    # Fire 5 requests concurrently
    await asyncio.gather(*[record() for _ in range(5)])

    # 5 requests at 0.5s gap = at least 2.0s between first and last
    elapsed = times[-1] - times[0]
    assert elapsed >= 1.8, f"Requests bunched: {elapsed:.2f}s (expected >=1.8s)"


@pytest.mark.asyncio
async def test_rate_limiter_single_request_no_sleep():
    """A single request should not trigger any meaningful delay."""
    limiter = RateLimiter(rate_per_minute=60)

    start = time.monotonic()
    await limiter.wait()
    elapsed = time.monotonic() - start

    # With only 1 request, no spacing is needed
    assert elapsed < 0.5, f"Single request took {elapsed:.2f}s"


@pytest.mark.asyncio
async def test_rate_limiter_maintains_rate():
    """Over N requests the actual rate does not exceed the configured rate."""
    rate = 100  # 100/min = 0.6s gap
    limiter = RateLimiter(rate_per_minute=rate)
    n = 10

    times = []
    for _ in range(n):
        await limiter.wait()
        times.append(time.monotonic())

    # Total time should be at least (n - 1) * (60 / rate)
    min_expected = (n - 1) * (60.0 / rate)
    total = times[-1] - times[0]
    assert total >= min_expected * 0.9, (
        f"{n} requests at {rate}/min took {total:.2f}s, "
        f"expected >= {min_expected:.2f}s"
    )
