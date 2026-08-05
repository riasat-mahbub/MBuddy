"""Tests for MangaUpdates recursive letter-prefix crawl."""

import json
import tempfile
from pathlib import Path

import pytest

from ingestion.discovery.crawl_mangaupdates import (
    CRAWLER_ID,
    crawl_mangaupdates_sweep,
)
from ingestion.database import crawl_state_load, crawl_state_save, get_db


@pytest.fixture
def db_path():
    """Create a temporary SQLite DB with the required schema."""
    with tempfile.NamedTemporaryFile(suffix=".db", delete=False) as f:
        path = f.name

    db = get_db(path)
    db.executescript("""
        CREATE TABLE IF NOT EXISTS crawl_state (
            crawler TEXT NOT NULL PRIMARY KEY,
            state_json TEXT NOT NULL,
            updated_at TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS crawl_pages (
            source TEXT NOT NULL,
            medium TEXT NOT NULL,
            page_num INTEGER NOT NULL,
            data_json TEXT NOT NULL,
            saved_at TEXT NOT NULL,
            UNIQUE(source, medium, page_num)
        );
    """)
    db.commit()
    db.close()

    yield path

    Path(path).unlink(missing_ok=True)


def _save_state(db_path: str, state: dict):
    """Save a crawl state directly to the test DB."""
    db = get_db(db_path)
    crawl_state_save(db, CRAWLER_ID, state)
    db.close()


@pytest.mark.asyncio
async def test_shutdown_does_not_mark_finished(db_path, monkeypatch):
    """When SIGINT interrupts the crawl, finished MUST stay False so resume works.

    Regression: the for-loop in crawl_leaf phase breaks on _shutdown but the
    following lines unconditionally set finished=True and saved it, making
    every subsequent run think the sweep was complete.
    """
    import ingestion.discovery.crawl_mangaupdates as mod

    # Seed state: discovery is done, 3 leaves remain to crawl
    state = {
        "phase": "crawl",
        "leaves": [("aa", 10), ("ab", 5), ("ac", 3)],
        "leaf_idx": 0,
        "leaf_page": 1,
        "page_num": 0,
        "total_unique": 0,
        "finished": False,
    }
    _save_state(db_path, state)

    # Monkey-patch _crawl_leaf to simulate an interrupt during the first leaf
    # by setting the module-level _shutdown flag.
    original_crawl_leaf = mod._crawl_leaf

    async def _crawl_leaf_interrupt(*args, **kwargs):
        mod._shutdown = True
        return (5, 1)  # saved=5, page_num=1

    monkeypatch.setattr(mod, "_crawl_leaf", _crawl_leaf_interrupt)

    try:
        result = await crawl_mangaupdates_sweep(
            resume=True,
            db_path=db_path,
            force=False,
        )
    finally:
        mod._shutdown = False

    # Should NOT be marked finished
    db = get_db(db_path)
    try:
        saved = crawl_state_load(db, CRAWLER_ID)
    finally:
        db.close()
    assert saved is not None
    assert saved["finished"] is False, (
        f"finished should be False after interrupt, got {saved['finished']}. "
        f"Full state: {json.dumps(saved)}"
    )
    # leaf_idx should have advanced (the first leaf was crawled)
    assert saved["leaf_idx"] == 1
    assert saved["total_unique"] == 5
