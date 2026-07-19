import re

from ingestion.parsers import empty_canonical


SOURCE_PATTERNS = {
    "mal": re.compile(r"myanimelist\.net/anime/(\d+)"),
    "anilist": re.compile(r"anilist\.co/anime/(\d+)"),
    "anidb": re.compile(r"anidb\.net/anime/(\d+)"),
    "kitsu": re.compile(r"kitsu\.(?:app|io)/anime/(\d+)"),
    "anisearch": re.compile(r"anisearch\.com/anime/(\d+)"),
    "livechart": re.compile(r"livechart\.me/anime/(\d+)"),
    "simkl": re.compile(r"simkl\.com/anime/(\d+)"),
    "ann": re.compile(r"animenewsnetwork\.com/encyclopedia/anime\.php\?id=(\d+)"),
    "animeplanet": re.compile(r"anime-planet\.com/anime/([^/]+)"),
    "animecountdown": re.compile(r"animecountdown\.com/(\d+)"),
}


def extract_ids(sources: list[str]) -> dict[str, str]:
    ids = {}
    for url in sources:
        for provider, pattern in SOURCE_PATTERNS.items():
            m = pattern.search(url)
            if m:
                ids[provider] = m.group(1)
                break
    return ids


def parse(raw: dict) -> dict:
    c = empty_canonical()
    c["source"] = "manami"
    c["source_id"] = str(raw.get("title", ""))

    c["media_type"] = "anime"

    # Titles
    synonyms = list(raw.get("synonyms") or [])
    c["titles"] = {
        "en": None,
        "ja": None,
        "romaji": raw.get("title"),
        "synonyms": synonyms,
    }
    c["status"] = raw.get("status")
    c["type"] = raw.get("type")

    # Type-specific
    fmt = raw.get("type", "").upper()
    c["episodes"] = raw.get("episodes")
    if fmt == "TV":
        c["source_material"] = "original"
    elif fmt == "MOVIE":
        c["source_material"] = "movie"

    # Season/year
    season_info = raw.get("animeSeason") or {}
    c["season"] = season_info.get("season")
    c["year"] = season_info.get("year")

    # Studios (from producers list)
    c["studios"] = [s for s in (raw.get("studios") or []) if s]
    c["producers"] = [p for p in (raw.get("producers") or []) if p]

    # Tags
    tags_raw = raw.get("tags") or []
    c["tags"] = [{"name": t, "rank": None, "source": "manami"} for t in tags_raw if t]

    # Score
    score_info = raw.get("score") or {}
    if score_info.get("arithmeticMean"):
        c["score"] = int(score_info["arithmeticMean"] * 10)

    # External IDs
    c["external_ids"] = extract_ids(raw.get("sources") or [])

    # Image
    c["image_url"] = raw.get("picture")

    # Relations (links to other anime, but no structured relation type)
    related = raw.get("relatedAnime") or []
    c["relations"] = [
        {"type": "related", "target_url": url, "target_id": None}
        for url in related
    ]

    return c
