import logging
import signal
from typing import Any

import httpx

from ingestion.database import (
    crawl_page_save,
    crawl_state_load,
    crawl_state_save,
    get_db,
)
from ingestion.retry import RateLimiter, retry_request

logger = logging.getLogger(__name__)

ANILIST_API = "https://graphql.anilist.co"

ANIME_QUERY = """
query ($id: Int, $idMal: Int, $search: String) {
  Media(id: $id, idMal: $idMal, search: $search, type: ANIME) {
    id
    idMal
    title { romaji english native }
    description
    type
    format
    status
    season
    seasonYear
    episodes
    duration
    source
    genres
    tags { name rank isMediaSpoiler }
    averageScore
    meanScore
    popularity
    favourites
    coverImage { large color }
    bannerImage
    studios { nodes { name isAnimationStudio } }
    staff { edges { role node { id name { full } image { large } } } }
    characters { edges { role voiceActors { id name { full } } node { id name { full } image { large } description } } }
    relations { edges { relationType node { id title { romaji } type format } } }
    recommendations { edges { node { mediaRecommendation { id title { romaji } } rating } } }
    externalLinks { site url id }
    isAdult
    countryOfOrigin
    updatedAt
  }
}
"""

MANGA_QUERY = """
query ($id: Int, $idMal: Int, $search: String) {
  Media(id: $id, idMal: $idMal, search: $search, type: MANGA) {
    id
    idMal
    title { romaji english native }
    description
    type
    format
    status
    chapters
    volumes
    genres
    tags { name rank isMediaSpoiler }
    averageScore
    meanScore
    popularity
    favourites
    coverImage { large color }
    bannerImage
    staff { edges { role node { id name { full } image { large } } } }
    characters { edges { role node { id name { full } image { large } description } } }
    relations { edges { relationType node { id title { romaji } type format } } }
    recommendations { edges { node { mediaRecommendation { id title { romaji } } rating } } }
    externalLinks { site url id }
    isAdult
    countryOfOrigin
    updatedAt
  }
}
"""

MANGA_DISCOVERY_QUERY = """
query ($page: Int, $perPage: Int) {
  Page(page: $page, perPage: $perPage) {
    pageInfo {
      total currentPage lastPage hasNextPage perPage
    }
    media(type: MANGA, sort: ID) {
      id
      idMal
      title { romaji english native }
      synonyms
      description
      type
      format
      status
      chapters
      volumes
      genres
      tags { name rank isMediaSpoiler }
      averageScore
      meanScore
      popularity
      favourites
      coverImage { large color }
      bannerImage
      staff { edges { role node { id name { full } image { large } } } }
      characters { edges { role node { id name { full } image { large } description } } }
      relations { edges { relationType node { id title { romaji } type format } } }
      recommendations { edges { node { mediaRecommendation { id title { romaji } } rating } } }
      externalLinks { site url id }
      isAdult
      countryOfOrigin
      updatedAt
    }
  }
}
"""

ANIME_DISCOVERY_QUERY = """
query ($page: Int, $perPage: Int) {
  Page(page: $page, perPage: $perPage) {
    pageInfo {
      total currentPage lastPage hasNextPage perPage
    }
    media(type: ANIME, sort: ID) {
      id
      idMal
      title { romaji english native }
      synonyms
      description
      type
      format
      status
      season
      seasonYear
      episodes
      duration
      source
      genres
      tags { name rank isMediaSpoiler }
      averageScore
      meanScore
      popularity
      favourites
      coverImage { large color }
      bannerImage
      studios { nodes { name isAnimationStudio } }
      staff { edges { role node { id name { full } image { large } } } }
      characters { edges { role voiceActors { id name { full } } node { id name { full } image { large } description } } }
      relations { edges { relationType node { id title { romaji } type format } } }
      recommendations { edges { node { mediaRecommendation { id title { romaji } } rating } } }
      externalLinks { site url id }
      isAdult
      countryOfOrigin
      updatedAt
    }
  }
}
"""


class AniListFetcherBase:
    name = "anilist"
    rate_per_minute = 90

    def __init__(self, medium: str):
        self.medium = medium
        self.client = httpx.AsyncClient(timeout=30.0)
        self.rate_limiter = RateLimiter(self.rate_per_minute)
        self._query = MANGA_QUERY if medium == "manga" else ANIME_QUERY
        self._discovery_query = MANGA_DISCOVERY_QUERY if medium == "manga" else ANIME_DISCOVERY_QUERY

    async def _run_query(self, variables: dict) -> dict | None:
        data = await retry_request(
            self.client, "POST", ANILIST_API,
            rate_limiter=self.rate_limiter,
            json={"query": self._query, "variables": variables},
        )
        if data and data.get("data", {}).get("Media"):
            return data["data"]["Media"]
        return None

    async def fetch_by_id(self, media_id: int) -> dict | None:
        return await self._run_query({"id": media_id})

    async def search_by_mal_id(self, mal_id: int) -> dict | None:
        return await self._run_query({"idMal": mal_id})

    async def search_by_title(self, title: str) -> dict | None:
        return await self._run_query({"search": title})

    async def close(self):
        await self.client.aclose()

    async def crawl_all(
        self,
        page_size: int = 50,
        resume: bool = True,
        db_path: str | None = None,
        progress: Any = None,
    ) -> int:
        crawler_id = f"anilist_{self.medium}"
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
                state = saved_state or {"page": 0, "finished": False}
                if saved_state:
                    logger.info("Resumed from page %s", state.get("page", 0))
            else:
                state = {"page": 0, "finished": False}

            if state.get("finished"):
                logger.info("Crawl already marked finished.")
                return 0

            start_page = state.get("page", 0) + 1
            page = start_page
            page_size_effective = min(page_size, 50)
            total_known = False

            while True:
                if _shutdown:
                    logger.info("Shutdown requested, saving state at page %s", page)
                    crawl_state_save(db, crawler_id, {"page": page - 1, "finished": False})
                    break

                payload = {
                    "query": self._discovery_query,
                    "variables": {"page": page, "perPage": page_size_effective},
                }

                data = await retry_request(
                    self.client, "POST", ANILIST_API,
                    rate_limiter=self.rate_limiter,
                    json=payload,
                )
                if data is None:
                    logger.error("Page %s exhausted retries", page)
                    break

                page_info = data.get("data", {}).get("Page", {}).get("pageInfo", {})
                media = data.get("data", {}).get("Page", {}).get("media") or []

                if progress is not None and not total_known:
                    total = page_info.get("total")
                    if total:
                        progress.reset(total=total)
                        total_known = True

                crawl_page_save(db, "anilist", self.medium, page, data)

                count = len(media)
                total_saved += count
                has_next = page_info.get("hasNextPage")

                if progress is not None:
                    progress.update(count)

                state["page"] = page
                crawl_state_save(db, crawler_id, state)

                if not has_next:
                    state["finished"] = True
                    crawl_state_save(db, crawler_id, state)
                    break

                page += 1
        finally:
            db.close()

        return total_saved


class AniListAnimeFetcher(AniListFetcherBase):
    def __init__(self):
        super().__init__("anime")


class AniListMangaFetcher(AniListFetcherBase):
    def __init__(self):
        super().__init__("manga")
