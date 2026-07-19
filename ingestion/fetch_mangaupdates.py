from ingestion.base import SourceFetcher, logger

MU_API = "https://api.mangaupdates.com/v1"


class MangaUpdatesFetcher(SourceFetcher):
    name = "mangaupdates"
    rate_per_minute = 15

    def search(self, title: str) -> list[dict]:
        data = self._request("POST", f"{MU_API}/series/search", json={
            "search": title,
            "page": 1,
            "perPage": 5
        })
        if data and data.get("results"):
            return [r["record"] for r in data["results"]]
        return []

    def fetch_by_id(self, series_id: int) -> dict | None:
        return self._request("GET", f"{MU_API}/series/{series_id}")

    def fetch(self, slug: str, title: str) -> dict | None:
        results = self.search(title)
        if not results:
            logger.info(f"No MangaUpdates results for {slug} ('{title}')")
            return None

        # Take first result as best match
        best = results[0]
        series_id = best.get("id")
        if series_id:
            detail = self.fetch_by_id(series_id)
            if detail:
                self.save_raw(slug, detail)
                return detail
        return None
