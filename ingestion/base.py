import asyncio
import json
import time
import logging
from pathlib import Path
from typing import Any

import httpx

logger = logging.getLogger(__name__)


class SourceFetcher:
    name: str = ""
    base_url: str = ""
    rate_per_minute: int = 60
    medium: str = ""

    def __init__(
        self,
        data_dir: str = "data/discovery",
        headers: dict[str, str] | None = None,
        async_mode: bool = False,
    ):
        self.data_root = Path(data_dir)
        self.data_dir = self.data_root / self.medium / self.name
        self.data_dir.mkdir(parents=True, exist_ok=True)
        self._async = async_mode
        self._last_error: str | None = None
        if async_mode:
            self.client: httpx.AsyncClient | httpx.Client = httpx.AsyncClient(
                timeout=30.0, headers=headers or {}
            )
            self._rate_lock = asyncio.Lock()
        else:
            self.client = httpx.Client(timeout=30.0, headers=headers or {})
        self._request_times: list[float] = []

    # ── rate limiting ──────────────────────────────────────────────────

    def _rate_limit(self):
        now = time.time()
        window = 60.0
        self._request_times = [t for t in self._request_times if now - t < window]
        if len(self._request_times) >= self.rate_per_minute:
            sleep = self._request_times[0] + window - now
            if sleep > 0:
                logger.info(f"Rate limit: sleeping {sleep:.1f}s")
                time.sleep(sleep)
        self._request_times.append(time.time())

    async def _arate_limit(self):
        async with self._rate_lock:
            now = time.time()
            window = 60.0
            self._request_times = [t for t in self._request_times if now - t < window]
            if len(self._request_times) >= self.rate_per_minute:
                sleep = self._request_times[0] + window - now
                if sleep > 0:
                    logger.info(f"Rate limit: sleeping {sleep:.1f}s")
                    await asyncio.sleep(sleep)
            self._request_times.append(time.time())

    # ── request helpers ────────────────────────────────────────────────

    def _request(self, method: str, url: str, **kwargs) -> dict[str, Any] | None:
        self._rate_limit()
        self._last_error = None
        max_attempts = 5
        for attempt in range(max_attempts):
            try:
                resp = self.client.request(method, url, **kwargs)
                if resp.status_code == 429:
                    retry = int(resp.headers.get("Retry-After", "5"))
                    logger.warning(
                        f"429 rate limited, retrying in {retry}s "
                        f"(attempt {attempt+1}/{max_attempts})"
                    )
                    time.sleep(retry)
                    continue
                if resp.status_code == 504:
                    wait = 10 * (attempt + 1)
                    logger.warning(
                        f"504 gateway timeout, retrying in {wait}s "
                        f"(attempt {attempt+1}/{max_attempts})"
                    )
                    time.sleep(wait)
                    continue
                if resp.status_code in (502, 503):
                    wait = 10 * (attempt + 1)
                    logger.warning(
                        f"HTTP {resp.status_code}, retrying in {wait}s "
                        f"(attempt {attempt+1}/{max_attempts})"
                    )
                    time.sleep(wait)
                    continue
                if resp.status_code == 500:
                    wait = 5
                    logger.warning(
                        f"HTTP 500, retrying in {wait}s "
                        f"(attempt {attempt+1}/{max_attempts})"
                    )
                    time.sleep(wait)
                    continue
                resp.raise_for_status()
                return resp.json()
            except httpx.HTTPStatusError as e:
                status = e.response.status_code
                if status == 429:
                    retry = int(e.response.headers.get("Retry-After", "5"))
                    time.sleep(retry)
                    continue
                if status == 504:
                    wait = 10 * (attempt + 1)
                    logger.warning(
                        f"504 gateway timeout, retrying in {wait}s "
                        f"(attempt {attempt+1}/{max_attempts})"
                    )
                    time.sleep(wait)
                    continue
                if status in (502, 503):
                    wait = 10 * (attempt + 1)
                    logger.warning(
                        f"HTTP {status}, retrying in {wait}s "
                        f"(attempt {attempt+1}/{max_attempts})"
                    )
                    time.sleep(wait)
                    continue
                if status == 500:
                    wait = 5
                    logger.warning(
                        f"HTTP 500, retrying in {wait}s "
                        f"(attempt {attempt+1}/{max_attempts})"
                    )
                    time.sleep(wait)
                    continue
                if status == 404:
                    body = e.response.text[:500]
                    self._last_error = f"HTTP 404: {body}"
                    logger.warning(f"HTTP 404 for {url}: {body}")
                    return None
                self._last_error = f"HTTP {status}: {e}"
                logger.error(f"HTTP {status} for {url}: {e}")
                return None
            except httpx.RequestError as e:
                self._last_error = f"RequestError: {e}"
                logger.error(f"Request failed for {url}: {e}")
                time.sleep(5 * (attempt + 1))
        self._last_error = f"All {max_attempts} retries exhausted"
        logger.error(f"All {max_attempts} retries exhausted for {url}")
        return None

    async def _arequest(self, method: str, url: str, **kwargs) -> dict[str, Any] | None:
        await self._arate_limit()
        self._last_error = None
        max_attempts = 5
        for attempt in range(max_attempts):
            try:
                resp = await self.client.request(method, url, **kwargs)
                if resp.status_code == 429:
                    retry = int(resp.headers.get("Retry-After", "5"))
                    logger.warning(
                        f"429 rate limited, retrying in {retry}s "
                        f"(attempt {attempt+1}/{max_attempts})"
                    )
                    await asyncio.sleep(retry)
                    continue
                if resp.status_code == 504:
                    wait = 10 * (attempt + 1)
                    logger.warning(
                        f"504 gateway timeout, retrying in {wait}s "
                        f"(attempt {attempt+1}/{max_attempts})"
                    )
                    await asyncio.sleep(wait)
                    continue
                if resp.status_code in (502, 503):
                    wait = 10 * (attempt + 1)
                    logger.warning(
                        f"HTTP {resp.status_code}, retrying in {wait}s "
                        f"(attempt {attempt+1}/{max_attempts})"
                    )
                    await asyncio.sleep(wait)
                    continue
                if resp.status_code == 500:
                    wait = 5
                    logger.warning(
                        f"HTTP 500, retrying in {wait}s "
                        f"(attempt {attempt+1}/{max_attempts})"
                    )
                    await asyncio.sleep(wait)
                    continue
                resp.raise_for_status()
                return resp.json()
            except httpx.HTTPStatusError as e:
                status = e.response.status_code
                if status == 429:
                    retry = int(e.response.headers.get("Retry-After", "5"))
                    await asyncio.sleep(retry)
                    continue
                if status == 504:
                    wait = 10 * (attempt + 1)
                    logger.warning(
                        f"504 gateway timeout, retrying in {wait}s "
                        f"(attempt {attempt+1}/{max_attempts})"
                    )
                    await asyncio.sleep(wait)
                    continue
                if status in (502, 503):
                    wait = 10 * (attempt + 1)
                    logger.warning(
                        f"HTTP {status}, retrying in {wait}s "
                        f"(attempt {attempt+1}/{max_attempts})"
                    )
                    await asyncio.sleep(wait)
                    continue
                if status == 500:
                    wait = 5
                    logger.warning(
                        f"HTTP 500, retrying in {wait}s "
                        f"(attempt {attempt+1}/{max_attempts})"
                    )
                    await asyncio.sleep(wait)
                    continue
                if status == 404:
                    body = e.response.text[:500]
                    self._last_error = f"HTTP 404: {body}"
                    logger.warning(f"HTTP 404 for {url}: {body}")
                    return None
                self._last_error = f"HTTP {status}: {e}"
                logger.error(f"HTTP {status} for {url}: {e}")
                return None
            except httpx.RequestError as e:
                self._last_error = f"RequestError: {e}"
                logger.error(f"Request failed for {url}: {e}")
                await asyncio.sleep(5 * (attempt + 1))
        self._last_error = f"All {max_attempts} retries exhausted"
        logger.error(f"All {max_attempts} retries exhausted for {url}")
        return None

    # ── IO helpers ─────────────────────────────────────────────────────

    def save_raw(self, slug: str, data: dict[str, Any]):
        path = self.data_dir / f"{slug}.json"
        with open(path, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
        logger.info(f"Saved {path}")

    def load_raw(self, slug: str) -> dict[str, Any] | None:
        path = self.data_dir / f"{slug}.json"
        if not path.exists():
            return None
        with open(path, encoding="utf-8") as f:
            return json.load(f)

    def exists(self, slug: str) -> bool:
        return (self.data_dir / f"{slug}.json").exists()

    # ── context managers ───────────────────────────────────────────────

    def __enter__(self):
        return self

    def __exit__(self, *args):
        self.client.close()

    async def __aenter__(self):
        return self

    async def __aexit__(self, *args):
        await self.client.aclose()

    # ── abstract interface ─────────────────────────────────────────────

    def fetch(self, slug: str, source_id: int | str) -> dict | None:
        raise NotImplementedError

    async def afetch(self, slug: str, source_id: int | str) -> dict | None:
        raise NotImplementedError
