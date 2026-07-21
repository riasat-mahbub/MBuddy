from urllib.parse import quote

from ingestion.base import SourceFetcher, logger

KITSU_API = "https://kitsu.io/api/edge"


class KitsuFetcherBase(SourceFetcher):
    name = "kitsu"
    rate_per_minute = 60
    MEDIA_PATH: str = ""

    # ── Public sub-fetch methods (independently callable) ───────────────

    def fetch_media(self, kitsu_id: int) -> dict | None:
        endpoint = (
            f"{KITSU_API}/{self.MEDIA_PATH}/{kitsu_id}"
            f"?include=categories,genres"
        )
        data = self._request("GET", endpoint)
        if data and data.get("data"):
            return data
        return None

    async def afetch_media(self, kitsu_id: int) -> dict | None:
        endpoint = (
            f"{KITSU_API}/{self.MEDIA_PATH}/{kitsu_id}"
            f"?include=categories,genres"
        )
        data = await self._arequest("GET", endpoint)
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

    # ── Batch helpers (amortize rate limiting) ─────────────────────────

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

    # ── Full fetch (convenience — calls all sub-fetches) ───────────────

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

    # ── Lookup methods ─────────────────────────────────────────────────

    def fetch_by_mal_id(self, mal_id: int) -> dict | None:
        site_filter = f"myanimelist%2F{self.MEDIA_PATH}"
        endpoint = (
            f"{KITSU_API}/mappings"
            f"?filter[externalSite]={site_filter}"
            f"&filter[externalId]={mal_id}"
            f"&include=item"
        )
        data = self._request("GET", endpoint)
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
        site_filter = f"myanimelist%2F{self.MEDIA_PATH}"
        endpoint = (
            f"{KITSU_API}/mappings"
            f"?filter[externalSite]={site_filter}"
            f"&filter[externalId]={mal_id}"
            f"&include=item"
        )
        data = await self._arequest("GET", endpoint)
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
            f"{KITSU_API}/{self.MEDIA_PATH}"
            f"?filter[text]={quote(title)}"
        )
        data = self._request("GET", endpoint)
        if data and data.get("data"):
            return data["data"][0]
        return None

    async def asearch(self, title: str) -> dict | None:
        endpoint = (
            f"{KITSU_API}/{self.MEDIA_PATH}"
            f"?filter[text]={quote(title)}"
        )
        data = await self._arequest("GET", endpoint)
        if data and data.get("data"):
            return data["data"][0]
        return None

    # ── Fetch + save (simple interface) ────────────────────────────────

    def fetch(self, slug: str, source_id: int) -> dict | None:
        data = self.full_fetch(source_id)
        if data:
            self.save_raw(slug, data)
            return data
        logger.warning(f"No Kitsu data for {slug} (kitsu_id={source_id})")
        return None

    async def afetch(self, slug: str, source_id: int) -> dict | None:
        data = await self.afull_fetch(source_id)
        if data:
            self.save_raw(slug, data)
            return data
        logger.warning(f"No Kitsu data for {slug} (kitsu_id={source_id})")
        return None

    # ── Internal helpers ───────────────────────────────────────────────

    def _fetch_relationship(self, kitsu_id: int, rel_name: str) -> list | None:
        endpoint = f"{KITSU_API}/{self.MEDIA_PATH}/{kitsu_id}/{rel_name}"
        data = self._request("GET", endpoint)
        if data and data.get("data"):
            return data["data"]
        return None

    async def _afetch_relationship(self, kitsu_id: int, rel_name: str) -> list | None:
        endpoint = f"{KITSU_API}/{self.MEDIA_PATH}/{kitsu_id}/{rel_name}"
        data = await self._arequest("GET", endpoint)
        if data and data.get("data"):
            return data["data"]
        return None


class KitsuAnimeFetcher(KitsuFetcherBase):
    medium = "anime"
    MEDIA_PATH = "anime"


class KitsuMangaFetcher(KitsuFetcherBase):
    medium = "manga"
    MEDIA_PATH = "manga"
