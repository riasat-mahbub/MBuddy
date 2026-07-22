"""Extract AniList crawl pages into canonical raw_data entries.

Reads crawl_pages produced by AniListFetcherBase.crawl_all(), unpacks the
Page.media[] array, runs parse_anilist() on each Media dict, and saves the
canonical record to raw_data. Collects idMal values for MAL cross-referencing.
"""

import json
import logging
from typing import Any

from ingestion.database import crawl_state_load, crawl_state_save, get_db, raw_exists, raw_save
from ingestion.parsers.parse_anilist import parse as parse_anilist

logger = logging.getLogger(__name__)

EXTRACTOR_ID = "extract_anilist"


async def extract_anilist(
    medium: str,
    db_path: str | None = None,
    resume: bool = True,
    progress: Any = None,
) -> tuple[int, set[int]]:
    """Unpack AniList crawl_pages into per-entry canonical raw_data.

    Returns (count_saved, mal_ids_collected).
    """
    db = get_db(db_path)

    if resume:
        saved = crawl_state_load(db, EXTRACTOR_ID)
        state = saved or {"last_page": 0, "count": 0}
    else:
        state = {"last_page": 0, "count": 0}

    rows = db.execute(
        "SELECT page_num, medium, data_json FROM crawl_pages "
        "WHERE source = 'anilist' AND page_num > ? AND medium = ? "
        "ORDER BY page_num",
        (state["last_page"], medium),
    ).fetchall()

    mal_ids: set[int] = set()
    count = state["count"]
    last_page = state["last_page"]

    if progress is not None:
        progress.reset(total=len(rows))

    for row in rows:
        last_page = row["page_num"]
        page_data = json.loads(row["data_json"])
        page_media = page_data.get("data", {}).get("Page", {}).get("media") or []

        for media in page_media:
            media_id = media.get("id")
            if media_id is None:
                continue

            slug = f"anilist_{media_id}"
            if not raw_exists(db, "anilist", medium, slug):
                canonical = parse_anilist(media)
                raw_save(db, "anilist", medium, slug, canonical)
                count += 1

            # Collect MAL ID for cross-referencing
            id_mal = media.get("idMal")
            if id_mal is not None:
                mal_ids.add(id_mal)

        state = {"last_page": last_page, "count": count}
        crawl_state_save(db, EXTRACTOR_ID, state)

        if progress is not None:
            progress.update(1)

    state["finished"] = True
    crawl_state_save(db, EXTRACTOR_ID, state)

    db.close()
    logger.info("Extracted %s AniList entries to raw_data, collected %s MAL IDs.", count, len(mal_ids))
    return count, mal_ids
