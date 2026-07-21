from ingestion.base import SourceFetcher, logger

MU_API = "https://api.mangaupdates.com/v1"


class MangaUpdatesFetcher(SourceFetcher):
    name = "mangaupdates"
    medium = "manga"
    rate_per_minute = 15

    def search(self, title: str) -> list[dict]:
        data = self._request("POST", f"{MU_API}/series/search", json={
            "search": title,
            "page": 1,
            "perPage": 5,
        })
        if data and data.get("results"):
            records = []
            for r in data["results"]:
                record = r.get("record", {})
                if record.get("series_id"):
                    records.append(record)
            return records
        return []

    async def asearch(self, title: str) -> list[dict]:
        data = await self._arequest("POST", f"{MU_API}/series/search", json={
            "search": title,
            "page": 1,
            "perPage": 5,
        })
        if data and data.get("results"):
            records = []
            for r in data["results"]:
                record = r.get("record", {})
                if record.get("series_id"):
                    records.append(record)
            return records
        return []

    def fetch_by_id(self, series_id: int | str) -> dict | None:
        return self._request("GET", f"{MU_API}/series/{series_id}")

    async def afetch_by_id(self, series_id: int | str) -> dict | None:
        return await self._arequest("GET", f"{MU_API}/series/{series_id}")

    def fetch(self, slug: str, title: str) -> dict | None:
        results = self.search(title)
        if not results:
            logger.info(f"No MangaUpdates results for '{title}' ({slug})")
            return None
        best = results[0]
        series_id = best.get("series_id")
        title_match = best.get("title", "")
        logger.info(f"  Found '{title_match}' (series_id={series_id}) for '{title}' ({slug})")
        if series_id:
            detail = self.fetch_by_id(series_id)
            if detail:
                self.save_raw(slug, detail)
                return detail
            logger.warning(f"  Failed to fetch details for {slug} (series_id={series_id})")
        return None

    async def afetch(self, slug: str, title: str) -> dict | None:
        results = await self.asearch(title)
        if not results:
            logger.info(f"No MangaUpdates results for '{title}' ({slug})")
            return None
        best = results[0]
        series_id = best.get("series_id")
        title_match = best.get("title", "")
        logger.info(f"  Found '{title_match}' (series_id={series_id}) for '{title}' ({slug})")
        if series_id:
            detail = await self.afetch_by_id(series_id)
            if detail:
                self.save_raw(slug, detail)
                return detail
            logger.warning(f"  Failed to fetch details for {slug} (series_id={series_id})")
        return None
