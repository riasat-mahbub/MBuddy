import os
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


class MALFetcher(SourceFetcher):
    name = "mal"
    rate_per_minute = 45

    def __init__(self, data_dir: str = "data/discovery"):
        super().__init__(data_dir)
        client_id = os.getenv("MAL_CLIENT_ID")
        if not client_id:
            raise ValueError(
                "MAL_CLIENT_ID not set. Create a .env file with MAL_CLIENT_ID=<your client id>\n"
                "Get one at https://myanimelist.net/apiconfig"
            )
        self.client.headers.update({"X-MAL-CLIENT-ID": client_id})

    def fetch(self, slug: str, mal_id: int, media_type: str) -> dict | None:
        fields = MANGA_FIELDS if media_type == "manga" else ANIME_FIELDS
        endpoint = f"{MAL_API}/{'manga' if media_type == 'manga' else 'anime'}/{mal_id}"
        data = self._request("GET", endpoint, params={"fields": fields})
        if data:
            file_slug = f"{slug}_{media_type}"
            self.save_raw(file_slug, data)
            return data
        logger.warning(f"No MAL data for {slug} (mal_id={mal_id}, type={media_type})")
        return None
