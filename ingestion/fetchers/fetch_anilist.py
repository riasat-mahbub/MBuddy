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
query ($page: Int, $perPage: Int, $startDate_greater: FuzzyDateInt, $startDate_lesser: FuzzyDateInt) {
  Page(page: $page, perPage: $perPage) {
    pageInfo {
      total currentPage lastPage hasNextPage perPage
    }
    media(type: MANGA, sort: ID, startDate_greater: $startDate_greater, startDate_lesser: $startDate_lesser) {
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
query ($page: Int, $perPage: Int, $startDate_greater: FuzzyDateInt, $startDate_lesser: FuzzyDateInt) {
  Page(page: $page, perPage: $perPage) {
    pageInfo {
      total currentPage lastPage hasNextPage perPage
    }
    media(type: ANIME, sort: ID, startDate_greater: $startDate_greater, startDate_lesser: $startDate_lesser) {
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

    # Date range for monthly pagination (FuzzyDateInt: YYYYMMDD)
    _START_YEAR = 1900
    _END_YEAR = 2030

    @staticmethod
    def _ym_bounds(year: int, month: int) -> tuple[int, int]:
        """Return (startDate_greater, startDate_lesser) for a month.

        FuzzyDateInt format is YYYYMMDD, e.g. 20200400 = April 2020.
        """
        start = year * 10000 + month * 100
        if month == 12:
            end = (year + 1) * 10000 + 100  # January of next year
        else:
            end = year * 10000 + (month + 1) * 100
        return start, end

    @staticmethod
    def _next_ym(year: int, month: int) -> tuple[int, int]:
        """Advance to the next (year, month)."""
        if month == 12:
            return year + 1, 1
        return year, month + 1

    async def crawl_all(
        self,
        page_size: int = 50,
        resume: bool = True,
        db_path: str | None = None,
        progress: Any = None,
    ) -> dict:
        """Discover all media via monthly date-based pagination.

        AniList's ``Page`` query has a 5000-record ceiling. Monthly
        slicing with ``startDate_greater`` / ``startDate_lesser`` keeps
        each chunk well under 5000 entries (~800 max per month).

        State format: ``{"year": int, "month": int, "page": int, "finished": bool}``.
        Old page-based state auto-migrates.
        """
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
            # ── resolve state ─────────────────────────────────
            if resume:
                saved_state = crawl_state_load(db, crawler_id)
                if saved_state:
                    logger.info("Loaded saved state: %s", saved_state)
                    # Migrate old page-based or year-only state to monthly
                    if "month" not in saved_state:
                        logger.warning(
                            "=" * 60 + "\n"
                            "Old page-based AniList crawl state detected. The old crawl used\n"
                            "unfiltered pagination which capped at 5000 entries and may have\n"
                            "gaps. The new monthly date-based approach re-crawls everything \n"
                            "from %d-01 to ensure complete coverage.\n"
                            "  Old state: %s\n"
                            "  To accept this, just let it run.\n"
                            "  To skip AniList entirely, set SOURCES without 'anilist'.\n"
                            + "=" * 60,
                            self._START_YEAR, saved_state,
                        )
                        saved_state = {"year": self._START_YEAR, "month": 1, "page": 1, "finished": False}
                    state = saved_state
                else:
                    state = {"year": self._START_YEAR, "month": 1, "page": 1, "finished": False}
            else:
                state = {"year": self._START_YEAR, "month": 1, "page": 1, "finished": False}

            if state.get("finished"):
                logger.info("Crawl already marked finished.")
                return {"total_saved": 0, "already_finished": True}

            year = state.get("year", self._START_YEAR)
            month = state.get("month", 1)
            page = state.get("page", 1)
            page_size_effective = min(page_size, 50)

            # ── month × page loop ─────────────────────────────
            while year <= self._END_YEAR:
                if _shutdown:
                    logger.info("Shutdown at %04d-%02d page %s", year, month, page)
                    crawl_state_save(db, crawler_id, {"year": year, "month": month, "page": page, "finished": False})
                    break

                start_val, end_val = self._ym_bounds(year, month)

                payload = {
                    "query": self._discovery_query,
                    "variables": {
                        "page": page,
                        "perPage": page_size_effective,
                        "startDate_greater": start_val,
                        "startDate_lesser": end_val,
                    },
                }

                data = await retry_request(
                    self.client, "POST", ANILIST_API,
                    rate_limiter=self.rate_limiter,
                    json=payload,
                )
                if data is None:
                    logger.error("%04d-%02d page %s exhausted retries", year, month, page)
                    break

                page_info = data.get("data", {}).get("Page", {}).get("pageInfo", {})
                media = data.get("data", {}).get("Page", {}).get("media") or []

                # Compound page key for crawl_pages
                page_key = year * 1000000 + month * 1000 + page
                crawl_page_save(db, "anilist", self.medium, page_key, data)

                count = len(media)
                total_saved += count
                has_next = page_info.get("hasNextPage", False)

                if progress is not None:
                    progress.update(count)

                if has_next and count > 0:
                    page += 1
                    crawl_state_save(db, crawler_id, {"year": year, "month": month, "page": page, "finished": False})
                else:
                    # Month exhausted — advance to next month
                    logger.info("%04d-%02d: %s entries (total %s)", year, month, count, total_saved)
                    year, month = self._next_ym(year, month)
                    page = 1
                    crawl_state_save(db, crawler_id, {"year": year, "month": month, "page": 1, "finished": False})

            else:
                # Loop completed without break — all months done
                state = {"year": year, "month": month, "page": page, "finished": True}
                crawl_state_save(db, crawler_id, state)
                logger.info("Crawl complete: all months %s-%02d through %s-%02d processed",
                            self._START_YEAR, 1, self._END_YEAR, 12)
        finally:
            db.close()

        return {"total_saved": total_saved, "already_finished": False}


class AniListAnimeFetcher(AniListFetcherBase):
    def __init__(self):
        super().__init__("anime")


class AniListMangaFetcher(AniListFetcherBase):
    def __init__(self):
        super().__init__("manga")
