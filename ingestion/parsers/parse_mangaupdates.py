import re

from ingestion.parsers import empty_canonical


_STATUS_PATTERN = re.compile(
    r"(?:(\d+)\s+Volumes?\s*)?"
    r"\((Complete|Ongoing|Hiatus|Cancelled|Licensed)\)"
)


def _parse_status(raw_status: str | dict | None) -> tuple[str | None, int | None]:
    if raw_status is None:
        return None, None
    if isinstance(raw_status, dict):
        return raw_status.get("name"), None
    m = _STATUS_PATTERN.search(str(raw_status))
    if m:
        status = m.group(2).lower() if m.group(2) else None
        volumes = int(m.group(1)) if m.group(1) else None
        return status, volumes
    return str(raw_status), None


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
    parsed_status, volumes_from_status = _parse_status(raw.get("status"))
    c["status"] = parsed_status
    c["year"] = raw.get("year")
    c["image_url"] = ((raw.get("image") or {}).get("url") or {}).get("original")

    genres_raw = raw.get("genres") or []
    c["genres"] = [g["genre"] for g in genres_raw if isinstance(g, dict) and g.get("genre")]

    categories_raw = raw.get("categories") or []
    c["tags"] = [
        {
            "name": cat.get("category"),
            "votes": cat.get("votes", 0),
            "rank": cat.get("votes", 0),
        }
        for cat in categories_raw if isinstance(cat, dict) and cat.get("category")
    ]

    series_type = raw.get("type")
    if series_type in ("Manga", "Manhwa", "Manhua", "Novel"):
        c["demographic"] = series_type

    latest = raw.get("latest_chapter")
    if latest and isinstance(latest, int):
        c["last_released_chapter"] = latest

    authors_raw = raw.get("authors") or []
    staff_list = []
    for a in authors_raw:
        name = (a.get("name") or "").strip()
        role = a.get("role", "Author")
        if name:
            staff_list.append({"name": name, "role": role, "image_url": None, "source_id": None})
    c["staff"] = staff_list

    c["publishers"] = [p.get("publisher_name") for p in (raw.get("publishers") or []) if isinstance(p, dict)]
    c["licensed"] = raw.get("licensed", False)
    c["completed"] = raw.get("completed", False)

    bayesian = raw.get("bayesian_rating")
    if bayesian:
        c["score"] = int(bayesian * 10)
        c["raw_score"] = bayesian

    c["popularity"] = raw.get("popularity_rank", {}).get("month") if isinstance(raw.get("popularity_rank"), dict) else None

    c["external_ids"] = {"mangaupdates": str(raw.get("series_id", raw.get("id", "")))}

    if volumes_from_status and not raw.get("volumes"):
        c["volumes"] = volumes_from_status

    return c
