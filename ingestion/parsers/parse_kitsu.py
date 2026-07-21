from ingestion.parsers import empty_canonical


def _parse_rating(rating: str | None) -> float | None:
    if rating is None or rating == "" or rating.lower() == "null":
        return None
    try:
        return float(rating)
    except (ValueError, TypeError):
        return None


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

    included = raw.get("included") or []
    c["genres"] = [
        item["attributes"]["title"]
        for item in included
        if item.get("type") == "genres" and item.get("attributes", {}).get("title")
    ]
    c["tags"] = [
        {"name": item["attributes"]["title"], "rank": None, "votes": None}
        for item in included
        if item.get("type") == "categories" and item.get("attributes", {}).get("title")
    ]

    raw_rating = attrs.get("averageRating")
    parsed_rating = _parse_rating(raw_rating)
    c["score"] = int(parsed_rating) if parsed_rating is not None else None
    c["raw_score"] = parsed_rating
    c["popularity"] = attrs.get("popularityRank")
    c["rank"] = attrs.get("ratingRank")
    poster = attrs.get("posterImage") or {}
    c["image_url"] = poster.get("large") or poster.get("original")
    c["adult"] = bool(attrs.get("nsfw")) or (attrs.get("ageRating") in ("R18", "NSFW"))

    if c["media_type"] == "manga":
        c["chapters"] = attrs.get("chapterCount")
        c["volumes"] = attrs.get("volumeCount")
        c["serialization"] = attrs.get("serialization")
    else:
        c["episodes"] = attrs.get("episodeCount")
        c["duration"] = attrs.get("episodeLength")
        c["year"] = attrs.get("startDate")[:4] if attrs.get("startDate") else None
        c["season"] = attrs.get("season")
        c["format"] = attrs.get("subtype") or attrs.get("showType")

    c["external_ids"] = {"kitsu": str(raw.get("id", ""))}
    for m in raw.get("_mappings") or []:
        site = (m.get("attributes") or {}).get("externalSite", "")
        eid = (m.get("attributes") or {}).get("externalId", "")
        if site in ("myanimelist/anime", "myanimelist/manga"):
            c["external_ids"]["mal"] = eid
        elif site in ("anilist/anime", "anilist/manga"):
            c["external_ids"]["anilist"] = eid
        elif site == "anidb":
            c["external_ids"]["anidb"] = eid

    c["characters"] = [
        {
            "name": (ch.get("attributes") or {}).get("name"),
            "role": (ch.get("attributes") or {}).get("role"),
            "image_url": ((ch.get("attributes") or {}).get("image") or {}).get("original")
                        or ((ch.get("attributes") or {}).get("image") or {}).get("large"),
        }
        for ch in raw.get("_characters") or []
        if (ch.get("attributes") or {}).get("name")
    ]

    c["staff"] = [
        {
            "name": (st.get("attributes") or {}).get("name"),
            "role": (st.get("attributes") or {}).get("role"),
            "image_url": ((st.get("attributes") or {}).get("image") or {}).get("original")
                        or ((st.get("attributes") or {}).get("image") or {}).get("large"),
        }
        for st in raw.get("_staff") or []
        if (st.get("attributes") or {}).get("name")
    ]

    c["relations"] = [
        {
            "relation_type": (rel.get("attributes") or {}).get("role", "").lower(),
            "target_id": ((rel.get("relationships") or {})
                         .get("destination", {}).get("data", {}).get("id")),
        }
        for rel in raw.get("_media_relationships") or []
        if (rel.get("attributes") or {}).get("role")
    ]

    c["rating_frequencies"] = attrs.get("ratingFrequencies")
    c["favorites_count"] = attrs.get("favoritesCount")
    c["user_count"] = attrs.get("userCount")
    c["youtube_video_id"] = attrs.get("youtubeVideoId")
    c["age_rating_guide"] = attrs.get("ageRatingGuide")
    c["end_date"] = attrs.get("endDate")
    c["abbreviated_titles"] = attrs.get("abbreviatedTitles")
    c["slug"] = attrs.get("slug")
    cover = attrs.get("coverImage") or {}
    c["cover_image"] = cover.get("large") or cover.get("original")

    return c
