import asyncio
import logging
import time
from typing import Any, Callable

import httpx

logger = logging.getLogger(__name__)

RATE_WINDOW = 60.0
MAX_RETRIES = 5
BACKOFF_429_DEFAULT = 5
BACKOFF_5XX_BASE = 10
BACKOFF_500 = 5
BACKOFF_REQUEST_ERROR_BASE = 5


class RateLimiter:
    def __init__(self, rate_per_minute: int):
        self.rate_per_minute = rate_per_minute
        self._times: list[float] = []
        self._lock = asyncio.Lock()

    async def wait(self):
        async with self._lock:
            now = time.time()
            self._times = [t for t in self._times if now - t < RATE_WINDOW]
            if len(self._times) >= self.rate_per_minute:
                sleep = self._times[0] + RATE_WINDOW - now
                if sleep > 0:
                    logger.info(f"Rate limit: sleeping {sleep:.1f}s")
                    await asyncio.sleep(sleep)
                    # After sleep, trim again to clear dead timestamps
                    self._times = [t for t in self._times if time.time() - t < RATE_WINDOW]
            self._times.append(time.time())


def _delay_429(attempt: int, resp: httpx.Response) -> float:
    return int(resp.headers.get("Retry-After", str(BACKOFF_429_DEFAULT)))


def _delay_5xx(attempt: int, resp: httpx.Response) -> float:
    return BACKOFF_5XX_BASE * (attempt + 1)


_RETRY_DELAY: dict[int, Callable[[int, httpx.Response], float | None]] = {
    429: _delay_429,
    500: lambda a, r: BACKOFF_500,
    502: _delay_5xx,
    503: _delay_5xx,
    504: _delay_5xx,
}


async def retry_request(
    client: httpx.AsyncClient,
    method: str,
    url: str,
    *,
    rate_limiter: RateLimiter | None = None,
    **kwargs: Any,
) -> dict[str, Any] | None:
    for attempt in range(MAX_RETRIES):
        if rate_limiter:
            await rate_limiter.wait()

        try:
            resp = await client.request(method, url, **kwargs)
            delay_fn = _RETRY_DELAY.get(resp.status_code)
            if delay_fn is not None:
                wait = delay_fn(attempt, resp)
                logger.warning(f"HTTP {resp.status_code}, retrying in {wait}s")
                await asyncio.sleep(wait)
                continue
            resp.raise_for_status()
            return resp.json()
        except httpx.HTTPStatusError as e:
            status = e.response.status_code
            delay_fn = _RETRY_DELAY.get(status)
            if delay_fn is not None:
                wait = delay_fn(attempt, e.response)
                logger.warning(f"HTTP {status}, retrying in {wait}s")
                await asyncio.sleep(wait)
                continue
            if status == 404:
                logger.warning(f"HTTP 404 for {url}: {e.response.text[:500]}")
                return None
            logger.error(f"HTTP {status} for {url}: {e}")
            return None
        except httpx.RequestError as e:
            logger.error(f"Request failed for {url}: {e}")
            await asyncio.sleep(BACKOFF_REQUEST_ERROR_BASE * (attempt + 1))

    logger.error(f"All {MAX_RETRIES} retries exhausted for {url}")
    return None
