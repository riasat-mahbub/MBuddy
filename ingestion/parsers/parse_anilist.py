from ingestion.parsers import empty_canonical


def parse(raw: dict) -> dict:
    c = empty_canonical()
    c["source"] = "anilist"
    c["source_id"] = str(raw.get("id"))
    c["media_type"] = raw.get("type", "").lower()

    titles = raw.get("title") or {}
    c["titles"] = {
        "en": titles.get("english"),
        "ja": titles.get("native"),
        "romaji": titles.get("romaji"),
    }
    c["synopsis"] = raw.get("description")
    c["status"] = raw.get("status")
    c["genres"] = [g for g in (raw.get("genres") or []) if g]
    c["tags"] = [
        {"name": t["name"], "rank": t.get("rank"), "spoiler": t.get("isMediaSpoiler", False)}
        for t in (raw.get("tags") or [])
    ]
    c["score"] = raw.get("averageScore")
    c["raw_score"] = raw.get("averageScore")
    c["popularity"] = raw.get("popularity")
    c["image_url"] = (raw.get("coverImage") or {}).get("large")
    c["adult"] = raw.get("isAdult", False)
    c["country"] = raw.get("countryOfOrigin") or "JP"

    if c["media_type"] == "anime":
        c["episodes"] = raw.get("episodes")
        c["duration"] = raw.get("duration")
        c["season"] = raw.get("season")
        c["year"] = raw.get("seasonYear")
        c["source_material"] = raw.get("source")
        c["studios"] = [
            s["name"] for s in ((raw.get("studios") or {}).get("nodes") or [])
            if s.get("name")
        ]
    elif c["media_type"] == "manga":
        c["chapters"] = raw.get("chapters")
        c["volumes"] = raw.get("volumes")
        c["year"] = None

    c["external_ids"] = {"anilist": str(raw["id"])}
    if raw.get("idMal"):
        c["external_ids"]["mal"] = str(raw["idMal"])
    for link in raw.get("externalLinks") or []:
        site = (link.get("site") or "").lower().replace(" ", "")
        if site == "mangaupdates":
            eid = link.get("id")
            if eid is not None:
                c["external_ids"]["mangaupdates"] = str(eid)
        elif site == "anidb":
            eid = link.get("id")
            if eid is not None:
                c["external_ids"]["anidb"] = str(eid)
        elif site == "animeplanet":
            url = link.get("url")
            if url:
                c["external_ids"]["animeplanet"] = url
        elif site == "kitsu":
            eid = link.get("id")
            if eid is not None:
                c["external_ids"]["kitsu"] = str(eid)

    staff_list = []
    for edge in (raw.get("staff") or {}).get("edges") or []:
        node = edge.get("node") or {}
        name_obj = node.get("name") or {}
        staff_list.append({
            "name": name_obj.get("full"),
            "role": edge.get("role"),
            "image_url": ((node.get("image") or {}).get("large")),
            "source_id": str(node["id"]) if node.get("id") else None,
        })
    c["staff"] = staff_list

    char_list = []
    for edge in (raw.get("characters") or {}).get("edges") or []:
        node = edge.get("node") or {}
        name_obj = node.get("name") or {}
        char_list.append({
            "name": name_obj.get("full"),
            "role": edge.get("role"),
            "description": node.get("description"),
            "image_url": ((node.get("image") or {}).get("large")),
            "source_id": str(node["id"]) if node.get("id") else None,
        })
    c["characters"] = char_list

    rel_list = []
    for edge in (raw.get("relations") or {}).get("edges") or []:
        node = edge.get("node") or {}
        rel_list.append({
            "type": edge.get("relationType"),
            "target_id": str(node.get("id") or ""),
            "target_title": ((node.get("title") or {}).get("romaji")),
            "target_media_type": node.get("type", "").lower(),
            "target_format": node.get("format"),
        })
    c["relations"] = rel_list

    return c
