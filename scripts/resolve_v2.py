import logging
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from ingestion.fetchers.fetch_anilist import AniListAnimeFetcher, AniListMangaFetcher
from ingestion.fetchers.fetch_kitsu import KitsuAnimeFetcher, KitsuMangaFetcher

logging.basicConfig(level=logging.INFO, format="%(message)s")
logger = logging.getLogger("resolve_v2")

anilist_anime = AniListAnimeFetcher()
anilist_manga = AniListMangaFetcher()
kitsu_anime = KitsuAnimeFetcher()
kitsu_manga = KitsuMangaFetcher()

targets = [
    ("Planetes", "planetes", "manga"),
    ("Girls' Last Tour", "girls-last-tour", "manga"),
    ("Dorohedoro", "dorohedoro", "anime"),
    ("Dorohedoro", "dorohedoro", "manga"),
    ("Homunculus", "homunculus", "manga"),
    ("The Climber", "the-climber", "manga"),
    ("Sora yori mo Tooi Basho", "sora-yori", "anime"),
    ("Samurai Champloo", "samurai-champloo", "anime"),
    ("The Tatami Galaxy", "tatami-galaxy", "anime"),
    ("Yokohama Kaidashi Kikou", "yokohama-kaidashi-kikou", "manga"),
    ("Kuuchuu Buranko", "kuuchuu-buranko", "anime"),
    ("Emma", "emma", "manga"),
]

TITLE_QUERY = """
query ($search: String, $type: MediaType) {
  Media(search: $search, type: $type) {
    id
    idMal
    title { romaji english native }
  }
}
"""

print(f"{'Entry':<35} {'Medium':<8} {'AniList ID':<12} {'MAL ID':<10} {'Kitsu ID':<10} {'Title Match'}")
print("=" * 90)

for name, slug, medium in targets:
    mt = medium.upper()
    al_fetcher = anilist_anime if medium == "anime" else anilist_manga
    k_fetcher = kitsu_anime if medium == "anime" else kitsu_manga

    data = al_fetcher._request("POST", "https://graphql.anilist.co", json={
        "query": TITLE_QUERY,
        "variables": {"search": name, "type": mt},
    })
    anilist_id = None
    mal_id = None
    title_match = "?"
    if data and data.get("data", {}).get("Media"):
        media = data["data"]["Media"]
        anilist_id = media["id"]
        mal_id = media.get("idMal")
        romaji = (media.get("title") or {}).get("romaji", "")
        english = (media.get("title") or {}).get("english", "")
        title_match = romaji or english or ""
    else:
        alt_names = {
            "Sora yori mo Tooi Basho": "Sora yori mo Tooi Basho",
            "Kuuchuu Buranko": "Kuuchuu Buranko",
        }
        alt = alt_names.get(name, name)
        if alt != name:
            data = al_fetcher._request("POST", "https://graphql.anilist.co", json={
                "query": TITLE_QUERY,
                "variables": {"search": alt, "type": mt},
            })
            if data and data.get("data", {}).get("Media"):
                media = data["data"]["Media"]
                anilist_id = media["id"]
                mal_id = media.get("idMal")
                romaji = (media.get("title") or {}).get("romaji", "")
                english = (media.get("title") or {}).get("english", "")
                title_match = romaji or english or ""

    kitsu_id = None
    result = k_fetcher.search(name)
    if result and result.get("id"):
        kitsu_id = int(result["id"])
    else:
        if medium == "anime" and name == "Kuuchuu Buranko":
            result = k_fetcher.search("Trapeze")
        elif medium == "manga" and name == "Yokohama Kaidashi Kikou":
            result = k_fetcher.search("Yokohama Shopping Log")
        if result and result.get("id"):
            kitsu_id = int(result["id"])

    match_flag = "✓" if (anilist_id and name.lower() in title_match.lower()[:50]) else "?"
    print(f"{slug} ({name:<20}):  {medium:<8} {str(anilist_id or '—'):<12} {str(mal_id or '—'):<10} {str(kitsu_id or '—'):<10} {title_match[:40]}")
