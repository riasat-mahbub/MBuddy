from ingestion.parsers import empty_canonical


def parse(raw: dict) -> dict:
    c = empty_canonical()
    c["source"] = "mal"
    c["source_id"] = str(raw.get("id"))

    media_type = raw.get("media_type", "")
    if media_type in ("manga", "manhwa", "manhua", "light_novel", "doujinshi", "one_shot"):
        c["media_type"] = "manga"
    elif media_type in ("tv", "movie", "ova", "special", "ona", "music"):
        c["media_type"] = "anime"
    else:
        c["media_type"] = media_type

    c["titles"] = {
        "en": (raw.get("alternative_titles") or {}).get("en"),
        "ja": (raw.get("alternative_titles") or {}).get("ja"),
        "romaji": raw.get("title"),
    }
    c["synopsis"] = raw.get("synopsis")
    c["status"] = raw.get("status")
    c["genres"] = [g["name"] for g in (raw.get("genres") or []) if isinstance(g, dict) and g.get("name")]
    c["tags"] = []

    score = raw.get("mean")
    c["score"] = int(score * 10) if score else None
    c["raw_score"] = score
    c["popularity"] = raw.get("popularity")
    c["rank"] = raw.get("rank")
    c["image_url"] = (raw.get("main_picture") or {}).get("large")
    c["adult"] = raw.get("nsfw") in ("r18", "r18+")

    if c["media_type"] == "anime":
        c["episodes"] = raw.get("num_episodes")
        c["duration"] = raw.get("average_episode_duration")
        c["year"] = ((raw.get("start_season") or {}).get("year"))
        c["season"] = ((raw.get("start_season") or {}).get("season"))
        c["source_material"] = raw.get("source")
        c["studios"] = [s["name"] for s in (raw.get("studios") or []) if isinstance(s, dict) and s.get("name")]
        c["rating"] = raw.get("rating")
    elif c["media_type"] == "manga":
        c["chapters"] = raw.get("num_chapters")
        c["volumes"] = raw.get("num_volumes")
        serializations = raw.get("serialization") or []
        if serializations:
            c["serialization"] = serializations[0].get("name") if isinstance(serializations[0], dict) else None

    c["external_ids"] = {"mal": str(raw.get("id", ""))}

    authors_raw = raw.get("authors") or []
    staff_list = []
    for a in authors_raw:
        node = a.get("node") or {}
        first = node.get("first_name") or ""
        last = node.get("last_name") or ""
        name = f"{first} {last}".strip()
        if name:
            staff_list.append({
                "name": name,
                "role": a.get("role", "Author"),
                "image_url": None,
                "source_id": str(node.get("id")) if node.get("id") else None,
            })
    c["staff"] = staff_list

    rel_list = []
    for rel_type in ("related_anime", "related_manga"):
        for r in raw.get(rel_type) or []:
            node = r.get("node") or {}
            rel_list.append({
                "type": r.get("relation_type"),
                "target_id": str(node.get("id") or ""),
                "target_title": node.get("title"),
                "target_media_type": rel_type.replace("related_", ""),
            })
    c["relations"] = rel_list

    return c
