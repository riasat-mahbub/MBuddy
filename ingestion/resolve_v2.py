import logging
import sys
sys.path.insert(0, '/home/riasat/Projects/MBuddy')

from ingestion.fetch_anilist import AniListFetcher
from ingestion.fetch_kitsu import KitsuFetcher

logging.basicConfig(level=logging.INFO, format="%(message)s")
logger = logging.getLogger("resolve_v2")

anilist = AniListFetcher()
kitsu = KitsuFetcher()

# Entries needing correction or activation
# Format: (name, slug, medium, expected_title_check)
targets = [
    # Fix 3: 6 wrong entries — re-resolve via title search
    ("Planetes", "planetes", "manga"),
    ("Girls' Last Tour", "girls-last-tour", "manga"),
    ("Dorohedoro", "dorohedoro", "anime"),
    ("Dorohedoro", "dorohedoro", "manga"),
    ("Homunculus", "homunculus", "manga"),
    ("The Climber", "the-climber", "manga"),

    # Fix 5: 3 anime-only entries — activate
    ("Sora yori mo Tooi Basho", "sora-yori", "anime"),
    ("Samurai Champloo", "samurai-champloo", "anime"),
    ("The Tatami Galaxy", "tatami-galaxy", "anime"),

    # Fix 4: 3 obscure entries — add
    ("Yokohama Kaidashi Kikou", "yokohama-kaidashi-kikou", "manga"),
    ("Kuuchuu Buranko", "kuuchuu-buranko", "anime"),
    ("Emma", "emma", "manga"),
]

# GraphQL title search query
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

    # AniList title search
    data = anilist._request("POST", "https://graphql.anilist.co", json={
        "query": TITLE_QUERY,
        "variables": {"search": name, "type": mt}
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
        # Try alternate name
        alt_names = {
            "Sora yori mo Tooi Basho": "Sora yori mo Tooi Basho",
            "Kuuchuu Buranko": "Kuuchuu Buranko",
        }
        alt = alt_names.get(name, name)
        if alt != name:
            data = anilist._request("POST", "https://graphql.anilist.co", json={
                "query": TITLE_QUERY,
                "variables": {"search": alt, "type": mt}
            })
            if data and data.get("data", {}).get("Media"):
                media = data["data"]["Media"]
                anilist_id = media["id"]
                mal_id = media.get("idMal")
                romaji = (media.get("title") or {}).get("romaji", "")
                english = (media.get("title") or {}).get("english", "")
                title_match = romaji or english or ""

    # Kitsu title search
    kitsu_id = None
    result = kitsu.search(name, medium)
    if result and result.get("id"):
        kitsu_id = int(result["id"])
    else:
        if medium == "anime" and name == "Kuuchuu Buranko":
            result = kitsu.search("Trapeze", medium)
        elif medium == "manga" and name == "Yokohama Kaidashi Kikou":
            result = kitsu.search("Yokohama Shopping Log", medium)
        if result and result.get("id"):
            kitsu_id = int(result["id"])

    match_flag = "✓" if (anilist_id and name.lower() in title_match.lower()[:50]) else "?"
    print(f"{slug} ({name:<20}):  {medium:<8} {str(anilist_id or '—'):<12} {str(mal_id or '—'):<10} {str(kitsu_id or '—'):<10} {title_match[:40]}")
