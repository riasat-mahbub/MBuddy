from ingestion.base import SourceFetcher, logger

ANILIST_API = "https://graphql.anilist.co"

ANIME_QUERY = """
query ($id: Int) {
  Media(id: $id, type: ANIME) {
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
query ($id: Int) {
  Media(id: $id, type: MANGA) {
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


class AniListFetcher(SourceFetcher):
    name = "anilist"
    rate_per_minute = 90

    def search_by_mal_id(self, mal_id: int, media_type: str) -> dict | None:
        query = ANIME_QUERY if media_type == "anime" else MANGA_QUERY
        data = self._request("POST", ANILIST_API, json={
            "query": query,
            "variables": {"idMal": mal_id}
        })
        if data and data.get("data", {}).get("Media"):
            return data["data"]["Media"]
        return None

    def fetch(self, slug: str, media_id: int, media_type: str) -> dict | None:
        query = ANIME_QUERY if media_type == "anime" else MANGA_QUERY
        data = self._request("POST", ANILIST_API, json={
            "query": query,
            "variables": {"id": media_id}
        })
        if data and data.get("data", {}).get("Media"):
            media_data = data["data"]["Media"]
            file_slug = f"{slug}_{media_type}"
            self.save_raw(file_slug, media_data)
            return media_data
        logger.warning(f"No AniList data for {slug} (id={media_id}, type={media_type})")
        return None
