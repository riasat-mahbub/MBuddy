import asyncio
import logging
import signal
import time
from urllib.parse import quote

import httpx

from ingestion.database import (
    crawl_page_save,
    crawl_state_load,
    crawl_state_save,
    get_db,
)
from ingestion.retry import RateLimiter, retry_request, retry_request_async

logger = logging.getLogger(__name__)

KITSU_API = "https://kitsu.io/api/edge"
PAGE_LIMIT_EFFECTIVE = 20


class KitsuFetcherBase:
    name = "kitsu"
    rate_per_minute = 60

    def __init__(self, medium: str, async_mode: bool = False):
        self.medium = medium
        self._async = async_mode
        self._media_path = medium
        if async_mode:
            self.client: httpx.AsyncClient | httpx.Client = httpx.AsyncClient(timeout=30.0)
        else:
            self.client = httpx.Client(timeout=30.0)
        self.rate_limiter = RateLimiter(self.rate_per_minute)

    # ── Public sub-fetch methods ────────────────────────────────────

    def fetch_media(self, kitsu_id: int) -> dict | None:
        endpoint = (
            f"{KITSU_API}/{self._media_path}/{kitsu_id}"
            f"?include=categories,genres"
        )
        data = retry_request(self.client, "GET", endpoint, rate_limiter=self.rate_limiter)
        if data and data.get("data"):
            return data
        return None

    async def afetch_media(self, kitsu_id: int) -> dict | None:
        endpoint = (
            f"{KITSU_API}/{self._media_path}/{kitsu_id}"
            f"?include=categories,genres"
        )
        data = await retry_request_async(self.client, "GET", endpoint, rate_limiter=self.rate_limiter)
        if data and data.get("data"):
            return data
        return None

    def fetch_mappings(self, kitsu_id: int) -> list | None:
        return self._fetch_relationship(kitsu_id, "mappings")

    async def afetch_mappings(self, kitsu_id: int) -> list | None:
        return await self._afetch_relationship(kitsu_id, "mappings")

    def fetch_characters(self, kitsu_id: int) -> list | None:
        return self._fetch_relationship(kitsu_id, "characters")

    async def afetch_characters(self, kitsu_id: int) -> list | None:
        return await self._afetch_relationship(kitsu_id, "characters")

    def fetch_staff(self, kitsu_id: int) -> list | None:
        return self._fetch_relationship(kitsu_id, "staff")

    async def afetch_staff(self, kitsu_id: int) -> list | None:
        return await self._afetch_relationship(kitsu_id, "staff")

    def fetch_media_relationships(self, kitsu_id: int) -> list | None:
        return self._fetch_relationship(kitsu_id, "media-relationships")

    async def afetch_media_relationships(self, kitsu_id: int) -> list | None:
        return await self._afetch_relationship(kitsu_id, "media-relationships")

    # ── Batch helpers ───────────────────────────────────────────────

    def fetch_mappings_batch(self, kitsu_ids: list[int]) -> dict[int, list | None]:
        return {kid: self.fetch_mappings(kid) for kid in kitsu_ids}

    async def afetch_mappings_batch(self, kitsu_ids: list[int]) -> dict[int, list | None]:
        results = {}
        for kid in kitsu_ids:
            results[kid] = await self.afetch_mappings(kid)
        return results

    def fetch_characters_batch(self, kitsu_ids: list[int]) -> dict[int, list | None]:
        return {kid: self.fetch_characters(kid) for kid in kitsu_ids}

    async def afetch_characters_batch(self, kitsu_ids: list[int]) -> dict[int, list | None]:
        results = {}
        for kid in kitsu_ids:
            results[kid] = await self.afetch_characters(kid)
        return results

    def fetch_staff_batch(self, kitsu_ids: list[int]) -> dict[int, list | None]:
        return {kid: self.fetch_staff(kid) for kid in kitsu_ids}

    async def afetch_staff_batch(self, kitsu_ids: list[int]) -> dict[int, list | None]:
        results = {}
        for kid in kitsu_ids:
            results[kid] = await self.afetch_staff(kid)
        return results

    def fetch_media_relationships_batch(self, kitsu_ids: list[int]) -> dict[int, list | None]:
        return {kid: self.fetch_media_relationships(kid) for kid in kitsu_ids}

    async def afetch_media_relationships_batch(self, kitsu_ids: list[int]) -> dict[int, list | None]:
        results = {}
        for kid in kitsu_ids:
            results[kid] = await self.afetch_media_relationships(kid)
        return results

    # ── Full fetch ──────────────────────────────────────────────────

    def full_fetch(self, kitsu_id: int) -> dict | None:
        data = self.fetch_media(kitsu_id)
        if not data:
            return None
        data["_mappings"] = self.fetch_mappings(kitsu_id) or []
        data["_characters"] = self.fetch_characters(kitsu_id) or []
        data["_staff"] = self.fetch_staff(kitsu_id) or []
        data["_media_relationships"] = self.fetch_media_relationships(kitsu_id) or []
        return data

    async def afull_fetch(self, kitsu_id: int) -> dict | None:
        data = await self.afetch_media(kitsu_id)
        if not data:
            return None
        data["_mappings"] = (await self.afetch_mappings(kitsu_id)) or []
        data["_characters"] = (await self.afetch_characters(kitsu_id)) or []
        data["_staff"] = (await self.afetch_staff(kitsu_id)) or []
        data["_media_relationships"] = (await self.afetch_media_relationships(kitsu_id)) or []
        return data

    # ── Lookup methods ──────────────────────────────────────────────

    def fetch_by_mal_id(self, mal_id: int) -> dict | None:
        site_filter = f"myanimelist%2F{self._media_path}"
        endpoint = (
            f"{KITSU_API}/mappings"
            f"?filter[externalSite]={site_filter}"
            f"&filter[externalId]={mal_id}"
            f"&include=item"
        )
        data = retry_request(self.client, "GET", endpoint, rate_limiter=self.rate_limiter)
        if data and data.get("data"):
            mapping = data["data"][0]
            included = data.get("included") or []
            if included:
                return included[0]
            item_id = (mapping.get("relationships") or {}).get("item", {}).get("data", {}).get("id")
            if item_id:
                return self.fetch_media(int(item_id))
        return None

    async def afetch_by_mal_id(self, mal_id: int) -> dict | None:
        site_filter = f"myanimelist%2F{self._media_path}"
        endpoint = (
            f"{KITSU_API}/mappings"
            f"?filter[externalSite]={site_filter}"
            f"&filter[externalId]={mal_id}"
            f"&include=item"
        )
        data = await retry_request_async(self.client, "GET", endpoint, rate_limiter=self.rate_limiter)
        if data and data.get("data"):
            mapping = data["data"][0]
            included = data.get("included") or []
            if included:
                return included[0]
            item_id = (mapping.get("relationships") or {}).get("item", {}).get("data", {}).get("id")
            if item_id:
                return await self.afetch_media(int(item_id))
        return None

    def search(self, title: str) -> dict | None:
        endpoint = (
            f"{KITSU_API}/{self._media_path}"
            f"?filter[text]={quote(title)}"
        )
        data = retry_request(self.client, "GET", endpoint, rate_limiter=self.rate_limiter)
        if data and data.get("data"):
            return data["data"][0]
        return None

    async def asearch(self, title: str) -> dict | None:
        endpoint = (
            f"{KITSU_API}/{self._media_path}"
            f"?filter[text]={quote(title)}"
        )
        data = await retry_request_async(self.client, "GET", endpoint, rate_limiter=self.rate_limiter)
        if data and data.get("data"):
            return data["data"][0]
        return None

    # ── Internal helpers ────────────────────────────────────────────

    def _fetch_relationship(self, kitsu_id: int, rel_name: str) -> list | None:
        endpoint = f"{KITSU_API}/{self._media_path}/{kitsu_id}/{rel_name}"
        data = retry_request(self.client, "GET", endpoint, rate_limiter=self.rate_limiter)
        if data and data.get("data"):
            return data["data"]
        return None

    async def _afetch_relationship(self, kitsu_id: int, rel_name: str) -> list | None:
        endpoint = f"{KITSU_API}/{self._media_path}/{kitsu_id}/{rel_name}"
        data = await retry_request_async(self.client, "GET", endpoint, rate_limiter=self.rate_limiter)
        if data and data.get("data"):
            return data["data"]
        return None

    # ── Lifecycle ───────────────────────────────────────────────────

    def close(self):
        self.client.close()

    async def aclose(self):
        await self.client.aclose()

    # ── Discovery crawl ─────────────────────────────────────────────

    def crawl_all(
        self,
        limit: int = 20,
        resume: bool = True,
        db_path: str | None = None,
    ) -> int:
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
                logger.info("Krawl already marked finished.")
                return 0

            offset = state.get("offset", 0)
            total = state.get("total")

            while total is None or offset < total:
                if _shutdown:
                    logger.info("Shutdown requested, saving state at offset %s", offset)
                    crawl_state_save(db, crawler_id, {"offset": offset, "total": total, "finished": False})
                    break

                page_limit = min(limit, PAGE_LIMIT_EFFECTIVE)
                url = (
                    f"{KITSU_API}/{self._media_path}"
                    f"?page[limit]={page_limit}&page[offset]={offset}"
                    "&include=mappings"
                    "&fields[mappings]=externalSite,externalId"
                )

                data = retry_request(self.client, "GET", url, rate_limiter=self.rate_limiter)
                if data is None:
                    logger.error("Offset %s exhausted retries", offset)
                    break

                if total is None:
                    total = data.get("meta", {}).get("count", 0)
                    state["total"] = total
                    logger.info("Kitsu total entries: %s", total)

                entries = data.get("data", [])
                count = len(entries)
                total_saved += count

                crawl_page_save(db, "kitsu", self.medium, offset, data)

                logger.info(
                    "offset %s/%s: %s entries (total krewed: %s)",
                    offset, total, count, total_saved,
                )

                offset += page_limit
                state["offset"] = offset
                crawl_state_save(db, crawler_id, state)

                if count == 0:
                    break

            state["finished"] = True
            crawl_state_save(db, crawler_id, state)
            logger.info("Kitsu crawl complete: %s entries total.", total_saved)
        finally:
            db.close()

        return total_saved

    async def acrawl_all(
        self,
        limit: int = 20,
        resume: bool = True,
        db_path: str | None = None,
    ) -> int:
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
                return 0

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

                data = await retry_request_async(self.client, "GET", url, rate_limiter=self.rate_limiter)
                if data is None:
                    break

                if total is None:
                    total = data.get("meta", {}).get("count", 0)
                    state["total"] = total

                entries = data.get("data", [])
                count = len(entries)
                total_saved += count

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

        return total_saved


class KitsuAnimeFetcher(KitsuFetcherBase):
    def __init__(self, async_mode: bool = False):
        super().__init__("anime", async_mode=async_mode)


class KitsuMangaFetcher(KitsuFetcherBase):
    def __init__(self, async_mode: bool = False):
        super().__init__("manga", async_mode=async_mode)
