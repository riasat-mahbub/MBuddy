from ingestion.base import SourceFetcher, logger

JIKAN_API = "https://api.jikan.moe/v4"


class JikanFetcher(SourceFetcher):
    name = "jikan"
    rate_per_minute = 30

    def fetch(self, slug: str, mal_id: int, media_type: str) -> dict | None:
        endpoint = f"{JIKAN_API}/{'anime' if media_type == 'anime' else 'manga'}/{mal_id}/full"
        data = self._request("GET", endpoint)
        if data and data.get("data"):
            media_data = data["data"]
            self.save_raw(slug, media_data)
            return media_data

        logger.warning(f"No Jikan data for {slug} (mal_id={mal_id})")
        return None

    def fetch_reviews(self, slug: str, mal_id: int, media_type: str) -> list[dict]:
        endpoint = f"{JIKAN_API}/{'anime' if media_type == 'anime' else 'manga'}/{mal_id}/reviews"
        data = self._request("GET", endpoint)
        if data and data.get("data"):
            return data["data"]
        return []

    def fetch_recommendations(self, slug: str, mal_id: int, media_type: str) -> list[dict]:
        endpoint = f"{JIKAN_API}/{'anime' if media_type == 'anime' else 'manga'}/{mal_id}/recommendations"
        data = self._request("GET", endpoint)
        if data and data.get("data"):
            return data["data"]
        return []
