import logging

import httpx

from ingestion.retry import RateLimiter, retry_request, retry_request_async

logger = logging.getLogger(__name__)

MAL_API = "https://api.myanimelist.net/v2"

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


class MALFetcherBase:
    name = "mal"
    rate_per_minute = 45

    def __init__(self, client_id: str, medium: str, async_mode: bool = False):
        self.medium = medium
        self._async = async_mode
        self._url_part = medium
        self._fields = ANIME_FIELDS if medium == "anime" else MANGA_FIELDS
        headers = {"X-MAL-CLIENT-ID": client_id}
        if async_mode:
            self.client: httpx.AsyncClient | httpx.Client = httpx.AsyncClient(timeout=30.0, headers=headers)
        else:
            self.client = httpx.Client(timeout=30.0, headers=headers)
        self.rate_limiter = RateLimiter(self.rate_per_minute)

    def fetch(self, source_id: int) -> dict | None:
        endpoint = f"{MAL_API}/{self._url_part}/{source_id}"
        return retry_request(
            self.client, "GET", endpoint,
            rate_limiter=self.rate_limiter,
            params={"fields": self._fields},
        )

    async def afetch(self, source_id: int) -> dict | None:
        endpoint = f"{MAL_API}/{self._url_part}/{source_id}"
        return await retry_request_async(
            self.client, "GET", endpoint,
            rate_limiter=self.rate_limiter,
            params={"fields": self._fields},
        )

    def close(self):
        self.client.close()

    async def aclose(self):
        await self.client.aclose()


class MALAnimeFetcher(MALFetcherBase):
    def __init__(self, client_id: str, async_mode: bool = False):
        super().__init__(client_id, "anime", async_mode=async_mode)


class MALMangaFetcher(MALFetcherBase):
    def __init__(self, client_id: str, async_mode: bool = False):
        super().__init__(client_id, "manga", async_mode=async_mode)
