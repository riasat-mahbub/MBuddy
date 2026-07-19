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

    def __init__(self, data_dir: str = "data/discovery"):
        self.data_dir = Path(data_dir) / self.name
        self.data_dir.mkdir(parents=True, exist_ok=True)
        self.client = httpx.Client(timeout=30.0)
        self._request_times: list[float] = []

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

    def _request(self, method: str, url: str, **kwargs) -> dict[str, Any] | None:
        self._rate_limit()
        max_attempts = 5
        for attempt in range(max_attempts):
            try:
                resp = self.client.request(method, url, **kwargs)
                if resp.status_code == 429:
                    retry = int(resp.headers.get("Retry-After", "5"))
                    logger.warning(f"429 rate limited, retrying in {retry}s (attempt {attempt+1}/{max_attempts})")
                    time.sleep(retry)
                    continue
                if resp.status_code == 504:
                    wait = 10 * (attempt + 1)
                    logger.warning(f"504 gateway timeout, retrying in {wait}s (attempt {attempt+1}/{max_attempts})")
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
                    logger.warning(f"504 gateway timeout, retrying in {wait}s (attempt {attempt+1}/{max_attempts})")
                    time.sleep(wait)
                    continue
                if status == 404:
                    body = e.response.text[:500]
                    logger.warning(f"HTTP 404 for {url}: {body}")
                    return None
                logger.error(f"HTTP {status} for {url}: {e}")
                return None
            except httpx.RequestError as e:
                logger.error(f"Request failed for {url}: {e}")
                time.sleep(5 * (attempt + 1))
        logger.error(f"All {max_attempts} retries exhausted for {url}")
        return None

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

    def fetch(self, slug: str) -> dict[str, Any] | None:
        raise NotImplementedError
