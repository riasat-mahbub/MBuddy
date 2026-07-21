from ingestion.base import SourceFetcher, logger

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


class AniListFetcherBase(SourceFetcher):
    name = "anilist"
    rate_per_minute = 90
    QUERY: str = ""

    def _run_query(self, variables: dict) -> dict | None:
        data = self._request("POST", ANILIST_API, json={
            "query": self.QUERY,
            "variables": variables,
        })
        if data and data.get("data", {}).get("Media"):
            return data["data"]["Media"]
        return None

    async def _arun_query(self, variables: dict) -> dict | None:
        data = await self._arequest("POST", ANILIST_API, json={
            "query": self.QUERY,
            "variables": variables,
        })
        if data and data.get("data", {}).get("Media"):
            return data["data"]["Media"]
        return None

    def fetch_by_id(self, media_id: int) -> dict | None:
        return self._run_query({"id": media_id})

    async def afetch_by_id(self, media_id: int) -> dict | None:
        return await self._arun_query({"id": media_id})

    def search_by_mal_id(self, mal_id: int) -> dict | None:
        return self._run_query({"idMal": mal_id})

    async def asearch_by_mal_id(self, mal_id: int) -> dict | None:
        return await self._arun_query({"idMal": mal_id})

    def search_by_title(self, title: str) -> dict | None:
        return self._run_query({"search": title})

    async def asearch_by_title(self, title: str) -> dict | None:
        return await self._arun_query({"search": title})

    def fetch(self, slug: str, source_id: int) -> dict | None:
        data = self.fetch_by_id(source_id)
        if data:
            self.save_raw(slug, data)
            return data
        logger.warning(f"No AniList data for {slug} (id={source_id})")
        return None

    async def afetch(self, slug: str, source_id: int) -> dict | None:
        data = await self.afetch_by_id(source_id)
        if data:
            self.save_raw(slug, data)
            return data
        logger.warning(f"No AniList data for {slug} (id={source_id})")
        return None


class AniListAnimeFetcher(AniListFetcherBase):
    medium = "anime"
    QUERY = ANIME_QUERY


class AniListMangaFetcher(AniListFetcherBase):
    medium = "manga"
    QUERY = MANGA_QUERY
