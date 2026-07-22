"""Collect IDs from crawl pages for cross-source batch fetching.

- From MangaUpdates crawl_pages: extracts series_id from search result stubs.
- Returns deduplicated sets consumable by batch fetch cells.
"""

import json
import logging

from ingestion.database import get_db

logger = logging.getLogger(__name__)


async def collect_mu_series_ids(db_path: str | None = None) -> set[int]:
    """Extract all unique MangaUpdates series_id values from crawl_pages.

    Reads crawl_pages WHERE source='mangaupdates', unpacks
    ``results[].record.series_id`` from each page, and returns the
    deduplicated set.
    """
    db = get_db(db_path)

    rows = db.execute(
        "SELECT data_json FROM crawl_pages WHERE source = 'mangaupdates'"
    ).fetchall()

    series_ids: set[int] = set()

    for row in rows:
        page_data = json.loads(row["data_json"])
        results = page_data.get("results") or []
        for result in results:
            record = result.get("record") or {}
            sid = record.get("series_id")
            if sid is not None:
                series_ids.add(sid)

    db.close()
    logger.info("Collected %s unique MangaUpdates series IDs.", len(series_ids))
    return series_ids
