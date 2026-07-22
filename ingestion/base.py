import asyncio
import json
import time
import logging
from pathlib import Path
from sqlite3 import Connection
from typing import Any

import httpx

from ingestion.database import (
    DB_PATH as DEFAULT_DB_PATH,
    get_db,
    raw_exists,
    raw_load,
    raw_save,
)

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
        db_path: str | None = None,
    ):
        self.data_root = Path(data_dir)
        self.data_dir = self.data_root / self.medium / self.name
        self.data_dir.mkdir(parents=True, exist_ok=True)
        self._async = async_mode
        self._last_error: str | None = None
        self._sqlite_path = db_path
        self._db: Connection | None = None
        if async_mode:
            self.client: httpx.AsyncClient | httpx.Client = httpx.AsyncClient(
                timeout=30.0, headers=headers or {}
            )
            self._rate_lock = asyncio.Lock()
        else:
            self.client = httpx.Client(timeout=30.0, headers=headers or {})
        self._request_times: list[float] = []

    def _ensure_db(self) -> Connection:
        if self._db is None:
            if self._sqlite_path:
                self._db = get_db(str(self._sqlite_path))
            else:
                self._db = get_db()
        return self._db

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
        db = self._ensure_db()
        raw_save(db, self.name, self.medium, slug, data)
        logger.info(f"Saved {self.name}/{self.medium}/{slug}")

    def load_raw(self, slug: str) -> dict[str, Any] | None:
        db = self._ensure_db()
        return raw_load(db, self.name, self.medium, slug)

    def exists(self, slug: str) -> bool:
        db = self._ensure_db()
        return raw_exists(db, self.name, self.medium, slug)

    # ── context managers ───────────────────────────────────────────────

    def __enter__(self):
        return self

    def __exit__(self, *args):
        self.client.close()
        if self._db:
            self._db.close()

    async def __aenter__(self):
        return self

    async def __aexit__(self, *args):
        await self.client.aclose()
        if self._db:
            self._db.close()

    # ── abstract interface ─────────────────────────────────────────────

    def fetch(self, slug: str, source_id: int | str) -> dict | None:
        raise NotImplementedError

    async def afetch(self, slug: str, source_id: int | str) -> dict | None:
        raise NotImplementedError