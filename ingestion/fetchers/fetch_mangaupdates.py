import logging

import httpx
from rapidfuzz.fuzz import token_set_ratio

from ingestion.retry import RateLimiter, retry_request

logger = logging.getLogger(__name__)

MU_API = "https://api.mangaupdates.com/v1"


class MangaUpdatesFetcher:
    name = "mangaupdates"
    medium = "manga"
    rate_per_minute = 15

    def __init__(self):
        self.client = httpx.AsyncClient(timeout=30.0)
        self.rate_limiter = RateLimiter(self.rate_per_minute)

    async def search(self, title: str) -> list[dict]:
        data = await retry_request(
            self.client, "POST", f"{MU_API}/series/search",
            rate_limiter=self.rate_limiter,
            json={"search": title, "page": 1, "perPage": 5},
        )
        if data and data.get("results"):
            records = []
            for r in data["results"]:
                record = r.get("record", {})
                if record.get("series_id"):
                    records.append(record)
            return records
        return []

    async def fetch_by_id(self, series_id: int | str) -> dict | None:
        return await retry_request(
            self.client, "GET", f"{MU_API}/series/{series_id}",
            rate_limiter=self.rate_limiter,
        )

    def _best_match(self, title: str, results: list[dict]) -> dict | None:
        best_score = 0
        best_record = None
        for r in results:
            candidate = r.get("title", "")
            score = token_set_ratio(title.lower(), candidate.lower())
            if score > best_score:
                best_score = score
                best_record = r
        if best_record is None:
            logger.info(f"No MangaUpdates results for '{title}'")
            return None
        if best_score >= 90:
            logger.info(f"  MU fuzzy match '{title}' -> '{best_record.get('title')}' (score={best_score})")
            return best_record
        if best_score >= 80:
            logger.warning(
                f"  MU low-confidence match '{title}' -> "
                f"'{best_record.get('title')}' (score={best_score})"
            )
            return best_record
        logger.error(
            f"No match above 80 for '{title}' "
            f"(best='{best_record.get('title')}' score={best_score})"
        )
        return None

    async def fetch_by_title(self, title: str) -> dict | None:
        results = await self.search(title)
        if not results:
            logger.info(f"No MangaUpdates results for '{title}'")
            return None
        best = self._best_match(title, results)
        if best is None:
            return None
        series_id = best.get("series_id")
        if series_id:
            return await self.fetch_by_id(series_id)
        return None

    async def close(self):
        await self.client.aclose()
