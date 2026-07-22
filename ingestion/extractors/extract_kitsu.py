"""Extract Kitsu crawl pages into canonical raw_data entries.

Reads crawl_pages produced by KitsuFetcherBase.crawl_all(), resolves JSON:API
included resources per media item, runs parse_kitsu() on each, and saves the
canonical record to raw_data. Collects MAL IDs from mappings.
"""

import json
import logging
from typing import Any

from ingestion.database import crawl_state_load, crawl_state_save, get_db, raw_exists, raw_save
from ingestion.parsers.parse_kitsu import parse as parse_kitsu

logger = logging.getLogger(__name__)

EXTRACTOR_ID = "extract_kitsu"


def _build_included_index(included: list[dict]) -> dict[tuple[str, str], dict]:
    """Index included items by (type, id)."""
    idx: dict[tuple[str, str], dict] = {}
    for item in included:
        key = (item.get("type", ""), item.get("id", ""))
        idx[key] = item
    return idx


def _resolve_relationships(media_item: dict, idx: dict[tuple[str, str], dict]) -> dict:
    """Given a media item and an included index, return a wrapper dict
    suitable for parse_kitsu()::

        {
            "data": media_item_with_own_included,
            "included": [...],           # genres + categories scoped to this entry
            "_mappings": [...],           # mappings scoped to this entry
            "_characters": [],
            "_staff": [],
            "_media_relationships": [],
        }

    (characters, staff, and media-relationships are not in crawl pages —
    they'll need a later full_fetch enrichment pass.)
    """
    relationships = media_item.get("relationships") or {}
    scoped_included: list[dict] = []
    scoped_mappings: list[dict] = []

    # Collect genres
    genre_refs = (relationships.get("genres") or {}).get("data") or []
    for ref in genre_refs:
        key = (ref["type"], ref["id"])
        if key in idx:
            scoped_included.append(idx[key])

    # Collect categories
    cat_refs = (relationships.get("categories") or {}).get("data") or []
    for ref in cat_refs:
        key = (ref["type"], ref["id"])
        if key in idx:
            scoped_included.append(idx[key])

    # Collect mappings
    mapping_refs = (relationships.get("mappings") or {}).get("data") or []
    for ref in mapping_refs:
        key = (ref["type"], ref["id"])
        if key in idx:
            scoped_mappings.append(idx[key])

    return {
        "data": media_item,
        "included": scoped_included,
        "_mappings": scoped_mappings,
        "_characters": [],
        "_staff": [],
        "_media_relationships": [],
    }


def _collect_mal_ids(wrapper: dict) -> list[int]:
    """Extract MAL IDs from _mappings in a wrapper dict."""
    ids = []
    for m in wrapper.get("_mappings") or []:
        site = (m.get("attributes") or {}).get("externalSite", "")
        eid = (m.get("attributes") or {}).get("externalId", "")
        if site in ("myanimelist/anime", "myanimelist/manga"):
            try:
                ids.append(int(eid))
            except (ValueError, TypeError):
                pass
    return ids


async def extract_kitsu(
    medium: str,
    db_path: str | None = None,
    resume: bool = True,
    progress: Any = None,
) -> tuple[int, set[int]]:
    """Unpack Kitsu crawl_pages into per-entry canonical raw_data.

    Returns (count_saved, mal_ids_collected).
    """
    db = get_db(db_path)

    if resume:
        saved = crawl_state_load(db, EXTRACTOR_ID)
        state = saved or {"last_page_num": -1, "count": 0}
    else:
        state = {"last_page_num": -1, "count": 0}

    rows = db.execute(
        "SELECT page_num, medium, data_json FROM crawl_pages "
        "WHERE source = 'kitsu' AND page_num > ? AND medium = ? "
        "ORDER BY page_num",
        (state["last_page_num"], medium),
    ).fetchall()

    mal_ids: set[int] = set()
    count = state["count"]
    last_page_num = state["last_page_num"]

    if progress is not None:
        progress.reset(total=len(rows))

    for row in rows:
        last_page_num = row["page_num"]
        page_data = json.loads(row["data_json"])
        entries = page_data.get("data") or []
        raw_included = page_data.get("included") or []

        if not entries:
            if progress is not None:
                progress.update(1)
            continue

        included_index = _build_included_index(raw_included)

        for media_item in entries:
            kitsu_id = media_item.get("id")
            if kitsu_id is None:
                continue

            slug = f"kitsu_{kitsu_id}"
            if raw_exists(db, "kitsu", medium, slug):
                # Still collect MAL IDs even if already extracted
                wrapper = _resolve_relationships(media_item, included_index)
                mal_ids.update(_collect_mal_ids(wrapper))
                continue

            wrapper = _resolve_relationships(media_item, included_index)
            mal_ids.update(_collect_mal_ids(wrapper))

            canonical = parse_kitsu(wrapper)
            raw_save(db, "kitsu", medium, slug, canonical)
            count += 1

        state = {"last_page_num": last_page_num, "count": count}
        crawl_state_save(db, EXTRACTOR_ID, state)

        if progress is not None:
            progress.update(1)

    state["finished"] = True
    crawl_state_save(db, EXTRACTOR_ID, state)

    db.close()
    logger.info("Extracted %s Kitsu entries to raw_data, collected %s MAL IDs.", count, len(mal_ids))
    return count, mal_ids
