import logging
import signal
from typing import Any
from urllib.parse import quote

import httpx

from ingestion.database import (
    crawl_page_save,
    crawl_state_load,
    crawl_state_save,
    get_db,
)
from ingestion.retry import RateLimiter, retry_request

logger = logging.getLogger(__name__)

KITSU_API = "https://kitsu.io/api/edge"
PAGE_LIMIT_EFFECTIVE = 20


class KitsuFetcherBase:
    name = "kitsu"
    rate_per_minute = 60

    # Pagination: Kitsu uses proper JSON:API offset pagination
    # (page[limit] + page[offset]) — NOT incremental-ID iteration.
    # crawl_all() exhaustively covers the full catalog via meta.count.

    def __init__(self, medium: str):
        self.medium = medium
        self._media_path = medium
        self.client = httpx.AsyncClient(timeout=30.0)
        self.rate_limiter = RateLimiter(self.rate_per_minute)

    async def _fetch_relationship(self, kitsu_id: int, rel_name: str) -> list | None:
        endpoint = f"{KITSU_API}/{self._media_path}/{kitsu_id}/{rel_name}"
        data = await retry_request(self.client, "GET", endpoint, rate_limiter=self.rate_limiter)
        if data and data.get("data"):
            return data["data"]
        return None

    async def fetch_media(self, kitsu_id: int) -> dict | None:
        endpoint = (
            f"{KITSU_API}/{self._media_path}/{kitsu_id}"
            f"?include=categories,genres"
        )
        data = await retry_request(self.client, "GET", endpoint, rate_limiter=self.rate_limiter)
        if data and data.get("data"):
            return data
        return None

    async def fetch_mappings(self, kitsu_id: int) -> list | None:
        return await self._fetch_relationship(kitsu_id, "mappings")

    async def fetch_characters(self, kitsu_id: int) -> list | None:
        return await self._fetch_relationship(kitsu_id, "characters")

    async def fetch_staff(self, kitsu_id: int) -> list | None:
        return await self._fetch_relationship(kitsu_id, "staff")

    async def fetch_media_relationships(self, kitsu_id: int) -> list | None:
        return await self._fetch_relationship(kitsu_id, "media-relationships")

    async def fetch_mappings_batch(self, kitsu_ids: list[int]) -> dict[int, list | None]:
        results = {}
        for kid in kitsu_ids:
            results[kid] = await self.fetch_mappings(kid)
        return results

    async def fetch_characters_batch(self, kitsu_ids: list[int]) -> dict[int, list | None]:
        results = {}
        for kid in kitsu_ids:
            results[kid] = await self.fetch_characters(kid)
        return results

    async def fetch_staff_batch(self, kitsu_ids: list[int]) -> dict[int, list | None]:
        results = {}
        for kid in kitsu_ids:
            results[kid] = await self.fetch_staff(kid)
        return results

    async def fetch_media_relationships_batch(self, kitsu_ids: list[int]) -> dict[int, list | None]:
        results = {}
        for kid in kitsu_ids:
            results[kid] = await self.fetch_media_relationships(kid)
        return results

    async def full_fetch(self, kitsu_id: int) -> dict | None:
        data = await self.fetch_media(kitsu_id)
        if not data:
            return None
        data["_mappings"] = (await self.fetch_mappings(kitsu_id)) or []
        data["_characters"] = (await self.fetch_characters(kitsu_id)) or []
        data["_staff"] = (await self.fetch_staff(kitsu_id)) or []
        data["_media_relationships"] = (await self.fetch_media_relationships(kitsu_id)) or []
        return data

    async def fetch_by_mal_id(self, mal_id: int) -> dict | None:
        site_filter = f"myanimelist%2F{self._media_path}"
        endpoint = (
            f"{KITSU_API}/mappings"
            f"?filter[externalSite]={site_filter}"
            f"&filter[externalId]={mal_id}"
            f"&include=item"
        )
        data = await retry_request(self.client, "GET", endpoint, rate_limiter=self.rate_limiter)
        if data and data.get("data"):
            mapping = data["data"][0]
            included = data.get("included") or []
            if included:
                return included[0]
            item_id = (mapping.get("relationships") or {}).get("item", {}).get("data", {}).get("id")
            if item_id:
                return await self.fetch_media(int(item_id))
        return None

    async def search(self, title: str) -> dict | None:
        endpoint = (
            f"{KITSU_API}/{self._media_path}"
            f"?filter[text]={quote(title)}"
        )
        data = await retry_request(self.client, "GET", endpoint, rate_limiter=self.rate_limiter)
        if data and data.get("data"):
            return data["data"][0]
        return None

    async def close(self):
        await self.client.aclose()

    async def crawl_all(
        self,
        limit: int = 20,
        resume: bool = True,
        db_path: str | None = None,
        progress: Any = None,
    ) -> dict:
        """Crawl all media via Kitsu's native offset-based pagination.

        Kitsu's JSON:API ``/{medium}`` endpoint supports ``page[limit]``
        and ``page[offset]`` parameters, returning ``meta.count`` with
        the total number of entries.  This is **not** incremental-ID
        iteration — the offset pagination exhaustively covers the full
        catalog regardless of any ID gaps.

        Each API response (a page) is saved to ``crawl_pages`` via
        ``crawl_page_save()``.  State is checkpointed after every page
        so the crawl can be interrupted and resumed safely.
        """
        crawler_id = f"kitsu_{self.medium}"
        _shutdown = False

        def handle_sig(signum, frame):
            nonlocal _shutdown
            _shutdown = True

        signal.signal(signal.SIGINT, handle_sig)
        signal.signal(signal.SIGTERM, handle_sig)

        db = get_db(db_path)
        total_saved = 0

        try:
            if resume:
                saved_state = crawl_state_load(db, crawler_id)
                state = saved_state or {"offset": 0, "total": None, "finished": False}
                if saved_state:
                    logger.info("Resumed from offset %s", state.get("offset", 0))
            else:
                state = {"offset": 0, "total": None, "finished": False}

            if state.get("finished"):
                return {"total_saved": 0, "already_finished": True}

            offset = state.get("offset", 0)
            total = state.get("total")

            while total is None or offset < total:
                if _shutdown:
                    crawl_state_save(db, crawler_id, {"offset": offset, "total": total, "finished": False})
                    break

                page_limit = min(limit, PAGE_LIMIT_EFFECTIVE)
                url = (
                    f"{KITSU_API}/{self._media_path}"
                    f"?page[limit]={page_limit}&page[offset]={offset}"
                    "&include=mappings"
                    "&fields[mappings]=externalSite,externalId"
                )

                data = await retry_request(self.client, "GET", url, rate_limiter=self.rate_limiter)
                if data is None:
                    break

                if total is None:
                    total = data.get("meta", {}).get("count", 0)
                    state["total"] = total
                    if progress is not None:
                        progress.reset(total=total)

                entries = data.get("data", [])
                count = len(entries)
                total_saved += count

                if progress is not None:
                    progress.update(count)

                crawl_page_save(db, "kitsu", self.medium, offset, data)

                offset += page_limit
                state["offset"] = offset
                crawl_state_save(db, crawler_id, state)

                if count == 0:
                    break

            state["finished"] = True
            crawl_state_save(db, crawler_id, state)
        finally:
            db.close()

        return {"total_saved": total_saved, "already_finished": False}


class KitsuAnimeFetcher(KitsuFetcherBase):
    def __init__(self):
        super().__init__("anime")


class KitsuMangaFetcher(KitsuFetcherBase):
    def __init__(self):
        super().__init__("manga")
