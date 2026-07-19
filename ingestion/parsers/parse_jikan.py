from ingestion.parsers import empty_canonical


def parse(raw: dict) -> dict:
    c = empty_canonical()
    c["source"] = "jikan"
    c["source_id"] = str(raw.get("mal_id"))

    media_type = raw.get("type", "").lower()
    if media_type in ("manga", "manhwa", "manhua", "light novel", "doujinshi"):
        c["media_type"] = "manga"
    elif media_type in ("tv", "movie", "ova", "special", "ona", "music"):
        c["media_type"] = "anime"
    else:
        c["media_type"] = media_type

    c["titles"] = {
        "en": raw.get("title_english"),
        "ja": raw.get("title_japanese"),
        "romaji": raw.get("title"),
    }
    c["synopsis"] = raw.get("synopsis")
    c["status"] = raw.get("status")

    genres = raw.get("genres") or raw.get("demographics") or []
    c["genres"] = [g["name"] for g in genres if isinstance(g, dict) and g.get("name")]

    c["tags"] = []

    score = raw.get("score")
    c["score"] = int(score * 10) if score else None  # normalize to 0-100 like AniList

    c["popularity"] = raw.get("popularity")
    c["rank"] = raw.get("rank")
    c["image_url"] = ((raw.get("images") or {}).get("jpg") or {}).get("large_image_url")

    # Type-specific
    if c["media_type"] == "anime":
        c["episodes"] = raw.get("episodes")
        c["duration"] = raw.get("duration")
        c["season"] = raw.get("season")
        c["year"] = raw.get("year")
        c["source_material"] = raw.get("source")
        c["studios"] = [s["name"] for s in (raw.get("studios") or []) if s.get("name")]
        c["producers"] = [p["name"] for p in (raw.get("producers") or []) if p.get("name")]
        c["rating"] = raw.get("rating")
    elif c["media_type"] == "manga":
        c["chapters"] = raw.get("chapters")
        c["volumes"] = raw.get("volumes")
        c["year"] = raw.get("year")
        # Jikan groups demographics differently
        for demo in raw.get("demographics") or []:
            if not c.get("demographic"):
                c["demographic"] = demo.get("name")

    # External IDs
    c["external_ids"] = {"mal": str(raw.get("mal_id", ""))}
    for ext in raw.get("external") or []:
        name = (ext.get("name") or "").lower()
        url = ext.get("url") or ""
        if "anilist" in name:
            c["external_ids"]["anilist"] = ext.get("external_id", url.rsplit("/", 1)[-1])
        elif "anidb" in name:
            c["external_ids"]["anidb"] = ext.get("external_id", url.rsplit("/", 1)[-1])
        elif "kitsu" in name:
            c["external_ids"]["kitsu"] = ext.get("external_id", url.rsplit("/", 1)[-1])

    # Relations
    rel_list = []
    for r in raw.get("relations") or []:
        for entry in r.get("entry") or []:
            rel_list.append({
                "type": r.get("relation"),
                "target_id": str(entry.get("mal_id") or ""),
                "target_title": entry.get("name"),
                "target_media_type": entry.get("type", "").lower(),
            })
    c["relations"] = rel_list

    # Staff (detailed in /full endpoint)
    staff_list = []
    for edge in (raw.get("staff") or []):
        person = edge.get("person") or {}
        name_obj = person.get("name") or {}
        staff_list.append({
            "name": name_obj.get("full"),
            "role": edge.get("positions", [None])[0] if isinstance(edge.get("positions"), list) else None,
            "image_url": ((person.get("images") or {}).get("jpg") or {}).get("image_url"),
            "source_id": str(person.get("mal_id") or "") if person.get("mal_id") else None,
        })
    c["staff"] = staff_list

    # Characters
    char_list = []
    for edge in (raw.get("characters") or []):
        char = edge.get("character") or {}
        name_obj = char.get("name") or {}
        char_list.append({
            "name": name_obj.get("full"),
            "role": edge.get("role"),
            "description": None,
            "image_url": ((char.get("images") or {}).get("jpg") or {}).get("image_url"),
            "source_id": str(char.get("mal_id") or "") if char.get("mal_id") else None,
        })
    c["characters"] = char_list

    return c
