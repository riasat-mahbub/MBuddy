from ingestion.parsers import empty_canonical


def parse(raw: dict) -> dict:
    c = empty_canonical()
    c["source"] = "mangaupdates"
    c["source_id"] = str(raw.get("series_id", raw.get("id", "")))
    c["media_type"] = "manga"

    c["titles"] = {
        "en": raw.get("title"),
        "ja": None,
        "romaji": raw.get("title"),
    }
    c["synopsis"] = raw.get("description")
    c["status"] = raw.get("status", {}).get("name") if isinstance(raw.get("status"), dict) else raw.get("status")
    c["year"] = raw.get("year")
    c["image_url"] = ((raw.get("image") or {}).get("url") or {}).get("original")

    # Genres
    genres_raw = raw.get("genres") or []
    c["genres"] = [g["genre"] for g in genres_raw if isinstance(g, dict) and g.get("genre")]

    # Categories
    categories_raw = raw.get("categories") or []
    c["tags"] = [
        {
            "name": cat.get("category"),
            "votes": cat.get("vote", 0),
            "rank": cat.get("score") or cat.get("vote", 0),
        }
        for cat in categories_raw if isinstance(cat, dict) and cat.get("category")
    ]

    # Type
    series_type = raw.get("type")
    if series_type in ("Manga", "Manhwa", "Manhua", "Novel"):
        c["demographic"] = series_type

    # Latest chapter
    latest = raw.get("latest_chapter")
    if latest and isinstance(latest, int):
        c["chapters"] = latest

    # Authors / Staff
    authors_raw = raw.get("authors") or []
    staff_list = []
    for a in authors_raw:
        name = (a.get("name") or "").strip()
        role = a.get("role", "Author")
        if name:
            staff_list.append({"name": name, "role": role, "image_url": None, "source_id": None})
    c["staff"] = staff_list

    # External / Publisher info
    c["publishers"] = [p.get("publisher_name") for p in (raw.get("publishers") or []) if isinstance(p, dict)]
    c["licensed"] = raw.get("licensed", False)
    c["completed"] = raw.get("completed", False)

    # Score
    bayesian = raw.get("bayesian_rating")
    if bayesian:
        c["score"] = int(bayesian * 10)

    c["popularity"] = raw.get("popularity_rank", {}).get("month") if isinstance(raw.get("popularity_rank"), dict) else None

    # External IDs from the API response (limited)
    c["external_ids"] = {"mangaupdates": str(raw.get("series_id", raw.get("id", "")))}

    return c
