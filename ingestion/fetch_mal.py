from pathlib import Path

from dotenv import load_dotenv

from ingestion.base import SourceFetcher, logger

MAL_API = "https://api.myanimelist.net/v2"

load_dotenv(Path(__file__).resolve().parent.parent / ".env")

MANGA_FIELDS = (
    "id,title,main_picture,alternative_titles,start_date,end_date,"
    "synopsis,mean,rank,popularity,num_list_users,num_scoring_users,"
    "nsfw,media_type,status,genres,num_volumes,num_chapters,"
    "authors{first_name,last_name},pictures,background,"
    "related_anime,related_manga,recommendations,serialization{name}"
)

ANIME_FIELDS = (
    "id,title,main_picture,alternative_titles,start_date,end_date,"
    "synopsis,mean,rank,popularity,num_list_users,num_scoring_users,"
    "nsfw,media_type,status,genres,num_episodes,start_season,"
    "broadcast,source,average_episode_duration,rating,pictures,"
    "background,related_anime,related_manga,recommendations,studios,statistics"
)


class MALFetcherBase(SourceFetcher):
    name = "mal"
    rate_per_minute = 45
    FIELDS: str = ""
    URL_PART: str = ""

    def __init__(
        self,
        client_id: str,
        data_dir: str = "data/discovery",
        async_mode: bool = False,
    ):
        headers = {"X-MAL-CLIENT-ID": client_id}
        super().__init__(data_dir=data_dir, headers=headers, async_mode=async_mode)

    def fetch(self, slug: str, source_id: int) -> dict | None:
        endpoint = f"{MAL_API}/{self.URL_PART}/{source_id}"
        data = self._request("GET", endpoint, params={"fields": self.FIELDS})
        if data:
            self.save_raw(slug, data)
            return data
        logger.warning(f"No MAL data for {slug} (mal_id={source_id})")
        return None

    async def afetch(self, slug: str, source_id: int) -> dict | None:
        endpoint = f"{MAL_API}/{self.URL_PART}/{source_id}"
        data = await self._arequest("GET", endpoint, params={"fields": self.FIELDS})
        if data:
            self.save_raw(slug, data)
            return data
        logger.warning(f"No MAL data for {slug} (mal_id={source_id})")
        return None


class MALAnimeFetcher(MALFetcherBase):
    medium = "anime"
    FIELDS = ANIME_FIELDS
    URL_PART = "anime"


class MALMangaFetcher(MALFetcherBase):
    medium = "manga"
    FIELDS = MANGA_FIELDS
    URL_PART = "manga"
