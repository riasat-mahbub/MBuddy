from rapidfuzz.fuzz import token_set_ratio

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
            self._last_error = f"No MangaUpdates results for '{title}'"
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
        self._last_error = (
            f"No match above 80 for '{title}' "
            f"(best='{best_record.get('title')}' score={best_score})"
        )
        logger.error(self._last_error)
        return None

    def fetch(self, slug: str, title: str) -> dict | None:
        results = self.search(title)
        if not results:
            self._last_error = f"No MangaUpdates results for '{title}' ({slug})"
            logger.info(self._last_error)
            return None
        best = self._best_match(title, results)
        if best is None:
            return None
        series_id = best.get("series_id")
        if series_id:
            detail = self.fetch_by_id(series_id)
            if detail:
                self.save_raw(slug, detail)
                return detail
            self._last_error = f"Failed to fetch details for {slug} (series_id={series_id})"
            logger.warning(self._last_error)
        return None

    async def afetch(self, slug: str, title: str) -> dict | None:
        results = await self.asearch(title)
        if not results:
            self._last_error = f"No MangaUpdates results for '{title}' ({slug})"
            logger.info(self._last_error)
            return None
        best = self._best_match(title, results)
        if best is None:
            return None
        series_id = best.get("series_id")
        if series_id:
            detail = await self.afetch_by_id(series_id)
            if detail:
                self.save_raw(slug, detail)
                return detail
            self._last_error = f"Failed to fetch details for {slug} (series_id={series_id})"
            logger.warning(self._last_error)
        return None
