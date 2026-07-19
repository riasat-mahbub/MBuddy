from urllib.parse import quote

from ingestion.base import SourceFetcher, logger

KITSU_API = "https://kitsu.io/api/edge"


class KitsuFetcher(SourceFetcher):
    name = "kitsu"
    rate_per_minute = 60

    def _get_media(self, media_type: str, kitsu_id: int) -> dict | None:
        endpoint = f"{KITSU_API}/{'manga' if media_type == 'manga' else 'anime'}/{kitsu_id}"
        data = self._request("GET", endpoint)
        if data and data.get("data"):
            return data["data"]
        return None

    def fetch_by_mal_id(self, mal_id: int, media_type: str) -> dict | None:
        site_filter = f"myanimelist%2F{'manga' if media_type == 'manga' else 'anime'}"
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
                return self._get_media(media_type, int(item_id))
        return None

    def search(self, title: str, media_type: str) -> dict | None:
        endpoint = (
            f"{KITSU_API}/{'manga' if media_type == 'manga' else 'anime'}"
            f"?filter[text]={quote(title)}"
        )
        data = self._request("GET", endpoint)
        if data and data.get("data"):
            return data["data"][0]
        return None

    def fetch(self, slug: str, kitsu_id: int, media_type: str) -> dict | None:
        data = self._get_media(media_type, kitsu_id)
        if data:
            file_slug = f"{slug}_{media_type}"
            self.save_raw(file_slug, data)
            return data
        logger.warning(f"No Kitsu data for {slug} (kitsu_id={kitsu_id}, type={media_type})")
        return None
