from ingestion.parsers import empty_canonical


def parse(raw: dict) -> dict:
    c = empty_canonical()
    c["source"] = "kitsu"
    c["source_id"] = str(raw.get("id"))

    attrs = raw.get("attributes") or {}
    media_type = raw.get("type", "manga").lower()

    c["media_type"] = "manga" if media_type == "manga" else "anime"

    titles = attrs.get("titles") or {}
    c["titles"] = {
        "en": titles.get("en") or titles.get("en_us") or titles.get("en_jp"),
        "ja": titles.get("ja_jp"),
        "romaji": titles.get("en_jp") or titles.get("en"),
    }
    c["synopsis"] = attrs.get("synopsis") or attrs.get("description")
    c["status"] = attrs.get("status")
    c["genres"] = [g["name"] for g in (((raw.get("relationships") or {}).get("categories") or {}).get("data") or []) if isinstance(g, dict)]
    c["tags"] = []

    rating = attrs.get("averageRating")
    c["score"] = int(float(rating)) if rating and rating != "null" else None
    c["popularity"] = attrs.get("popularityRank")
    c["rank"] = attrs.get("ratingRank")
    c["image_url"] = (attrs.get("posterImage") or {}).get("large") or (attrs.get("posterImage") or {}).get("original")
    c["adult"] = attrs.get("nsfw", False) or attrs.get("ageRating") in ("R18", "NSFW")

    if c["media_type"] == "manga":
        c["chapters"] = attrs.get("chapterCount")
        c["volumes"] = attrs.get("volumeCount")
    else:
        c["episodes"] = attrs.get("episodeCount")
        c["duration"] = attrs.get("episodeLength")
        c["year"] = attrs.get("startDate")[:4] if attrs.get("startDate") else None
        c["season"] = attrs.get("season")

    c["external_ids"] = {"kitsu": str(raw.get("id", ""))}

    return c
