import asyncio
import logging
import time
from typing import Any

import httpx

logger = logging.getLogger(__name__)

RATE_WINDOW = 60.0
MAX_RETRIES = 5
RETRYABLE_STATUSES = {429, 500, 502, 503, 504}
BACKOFF_429_DEFAULT = 5
BACKOFF_5XX_BASE = 10
BACKOFF_500 = 5
BACKOFF_REQUEST_ERROR_BASE = 5


class RateLimiter:
    def __init__(self, rate_per_minute: int):
        self.rate_per_minute = rate_per_minute
        self._times: list[float] = []
        self._lock = asyncio.Lock()

    def wait_if_needed(self):
        now = time.time()
        self._times = [t for t in self._times if now - t < RATE_WINDOW]
        if len(self._times) >= self.rate_per_minute:
            sleep = self._times[0] + RATE_WINDOW - now
            if sleep > 0:
                logger.info(f"Rate limit: sleeping {sleep:.1f}s")
                time.sleep(sleep)
        self._times.append(time.time())

    async def await_if_needed(self):
        async with self._lock:
            now = time.time()
            self._times = [t for t in self._times if now - t < RATE_WINDOW]
            if len(self._times) >= self.rate_per_minute:
                sleep = self._times[0] + RATE_WINDOW - now
                if sleep > 0:
                    logger.info(f"Rate limit: sleeping {sleep:.1f}s")
                    await asyncio.sleep(sleep)
            self._times.append(time.time())


def retry_request(
    client: httpx.Client,
    method: str,
    url: str,
    *,
    rate_limiter: RateLimiter | None = None,
    **kwargs: Any,
) -> dict[str, Any] | None:
    if rate_limiter:
        rate_limiter.wait_if_needed()

    for attempt in range(MAX_RETRIES):
        try:
            resp = client.request(method, url, **kwargs)
            if resp.status_code == 429:
                retry = int(resp.headers.get("Retry-After", str(BACKOFF_429_DEFAULT)))
                logger.warning(f"429 rate limited, retrying in {retry}s (attempt {attempt+1}/{MAX_RETRIES})")
                time.sleep(retry)
                continue
            if resp.status_code in (502, 503, 504):
                wait = BACKOFF_5XX_BASE * (attempt + 1)
                logger.warning(f"HTTP {resp.status_code}, retrying in {wait}s (attempt {attempt+1}/{MAX_RETRIES})")
                time.sleep(wait)
                continue
            if resp.status_code == 500:
                logger.warning(f"HTTP 500, retrying in {BACKOFF_500}s (attempt {attempt+1}/{MAX_RETRIES})")
                time.sleep(BACKOFF_500)
                continue
            resp.raise_for_status()
            return resp.json()
        except httpx.HTTPStatusError as e:
            status = e.response.status_code
            if status == 429:
                retry = int(e.response.headers.get("Retry-After", str(BACKOFF_429_DEFAULT)))
                time.sleep(retry)
                continue
            if status in (502, 503, 504):
                wait = BACKOFF_5XX_BASE * (attempt + 1)
                logger.warning(f"HTTP {status}, retrying in {wait}s (attempt {attempt+1}/{MAX_RETRIES})")
                time.sleep(wait)
                continue
            if status == 500:
                logger.warning(f"HTTP 500, retrying in {BACKOFF_500}s (attempt {attempt+1}/{MAX_RETRIES})")
                time.sleep(BACKOFF_500)
                continue
            if status == 404:
                logger.warning(f"HTTP 404 for {url}: {e.response.text[:500]}")
                return None
            logger.error(f"HTTP {status} for {url}: {e}")
            return None
        except httpx.RequestError as e:
            logger.error(f"Request failed for {url}: {e}")
            time.sleep(BACKOFF_REQUEST_ERROR_BASE * (attempt + 1))

    logger.error(f"All {MAX_RETRIES} retries exhausted for {url}")
    return None


async def retry_request_async(
    client: httpx.AsyncClient,
    method: str,
    url: str,
    *,
    rate_limiter: RateLimiter | None = None,
    **kwargs: Any,
) -> dict[str, Any] | None:
    if rate_limiter:
        await rate_limiter.await_if_needed()

    for attempt in range(MAX_RETRIES):
        try:
            resp = await client.request(method, url, **kwargs)
            if resp.status_code == 429:
                retry = int(resp.headers.get("Retry-After", str(BACKOFF_429_DEFAULT)))
                logger.warning(f"429 rate limited, retrying in {retry}s (attempt {attempt+1}/{MAX_RETRIES})")
                await asyncio.sleep(retry)
                continue
            if resp.status_code in (502, 503, 504):
                wait = BACKOFF_5XX_BASE * (attempt + 1)
                logger.warning(f"HTTP {resp.status_code}, retrying in {wait}s (attempt {attempt+1}/{MAX_RETRIES})")
                await asyncio.sleep(wait)
                continue
            if resp.status_code == 500:
                logger.warning(f"HTTP 500, retrying in {BACKOFF_500}s (attempt {attempt+1}/{MAX_RETRIES})")
                await asyncio.sleep(BACKOFF_500)
                continue
            resp.raise_for_status()
            return resp.json()
        except httpx.HTTPStatusError as e:
            status = e.response.status_code
            if status == 429:
                retry = int(e.response.headers.get("Retry-After", str(BACKOFF_429_DEFAULT)))
                await asyncio.sleep(retry)
                continue
            if status in (502, 503, 504):
                wait = BACKOFF_5XX_BASE * (attempt + 1)
                logger.warning(f"HTTP {status}, retrying in {wait}s (attempt {attempt+1}/{MAX_RETRIES})")
                await asyncio.sleep(wait)
                continue
            if status == 500:
                logger.warning(f"HTTP 500, retrying in {BACKOFF_500}s (attempt {attempt+1}/{MAX_RETRIES})")
                await asyncio.sleep(BACKOFF_500)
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
