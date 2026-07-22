import json
import os
import sqlite3
from datetime import datetime, timezone
from pathlib import Path
from sqlite3 import Connection

DB_PATH = Path("data/ingestion.db")

SCHEMA_SQL = """
PRAGMA journal_mode=WAL;
PRAGMA foreign_keys=ON;

CREATE TABLE IF NOT EXISTS entries (
    slug TEXT NOT NULL,
    medium TEXT NOT NULL,
    PRIMARY KEY (slug, medium)
);

CREATE TABLE IF NOT EXISTS raw_data (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    source TEXT NOT NULL,
    medium TEXT NOT NULL,
    entry_slug TEXT NOT NULL,
    data_json TEXT NOT NULL,
    fetched_at TEXT NOT NULL,
    UNIQUE(source, medium, entry_slug)
);

CREATE TABLE IF NOT EXISTS crawl_pages (
    source TEXT NOT NULL,
    medium TEXT NOT NULL,
    page_num INTEGER NOT NULL,
    data_json TEXT NOT NULL,
    saved_at TEXT NOT NULL,
    UNIQUE(source, medium, page_num)
);

CREATE TABLE IF NOT EXISTS crawl_state (
    crawler TEXT NOT NULL PRIMARY KEY,
    state_json TEXT NOT NULL,
    updated_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS fetch_logs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    ts TEXT NOT NULL,
    event TEXT NOT NULL,
    source TEXT,
    medium TEXT,
    slug TEXT,
    source_id TEXT,
    reason TEXT,
    latency_ms REAL,
    extra TEXT
);

CREATE TABLE IF NOT EXISTS fetch_progress (
    run_id TEXT NOT NULL,
    source TEXT NOT NULL,
    slug TEXT NOT NULL,
    medium TEXT NOT NULL,
    status TEXT NOT NULL,
    error TEXT,
    fetched_at TEXT,
    PRIMARY KEY (run_id, source, slug, medium)
);

CREATE INDEX IF NOT EXISTS idx_raw_data_source_medium ON raw_data(source, medium);
CREATE INDEX IF NOT EXISTS idx_raw_data_slug ON raw_data(entry_slug, medium);
CREATE INDEX IF NOT EXISTS idx_fetch_progress_run ON fetch_progress(run_id);
CREATE INDEX IF NOT EXISTS idx_fetch_progress_status ON fetch_progress(run_id, status);
CREATE INDEX IF NOT EXISTS idx_fetch_logs_event ON fetch_logs(event);
CREATE INDEX IF NOT EXISTS idx_crawl_pages_source ON crawl_pages(source, medium);
"""


def get_db(path: str | None = None) -> Connection:
    p = Path(path or DB_PATH)
    p.parent.mkdir(parents=True, exist_ok=True)
    db = sqlite3.connect(str(p.absolute()))
    db.execute("PRAGMA journal_mode=WAL")
    db.execute("PRAGMA foreign_keys=ON")
    db.row_factory = sqlite3.Row
    return db


def init_schema(db: Connection):
    db.executescript(SCHEMA_SQL)
    db.commit()


def ensure_schema(db: Connection):
    db.execute("PRAGMA journal_mode=WAL")
    db.execute("PRAGMA foreign_keys=ON")
    db.row_factory = sqlite3.Row
    db.executescript(SCHEMA_SQL)
    db.commit()


def raw_exists(db: Connection, source: str, medium: str, slug: str) -> bool:
    row = db.execute(
        "SELECT 1 FROM raw_data WHERE source=? AND medium=? AND entry_slug=?",
        (source, medium, slug),
    ).fetchone()
    return row is not None


def raw_save(db: Connection, source: str, medium: str, entry_slug: str, data: dict):
    now = datetime.now(timezone.utc).isoformat()
    data_json = json.dumps(data, ensure_ascii=False)
    db.execute(
        "INSERT OR REPLACE INTO raw_data (source, medium, entry_slug, data_json, fetched_at) "
        "VALUES (?, ?, ?, ?, ?)",
        (source, medium, entry_slug, data_json, now),
    )
    db.commit()


def raw_load(db: Connection, source: str, medium: str, slug: str) -> dict | None:
    row = db.execute(
        "SELECT data_json FROM raw_data WHERE source=? AND medium=? AND entry_slug=?",
        (source, medium, slug),
    ).fetchone()
    if row:
        return json.loads(row["data_json"])
    return None


def fetch_progress_load(db: Connection, run_id: str) -> dict[str, dict[str, dict]]:
    result: dict[str, dict[str, dict]] = {}
    rows = db.execute(
        "SELECT source, slug, status, error FROM fetch_progress WHERE run_id=?",
        (run_id,),
    ).fetchall()
    for row in rows:
        source = row["source"]
        if source not in result:
            result[source] = {"completed": [], "failed": {}, "pending": []}
        if row["status"] == "completed":
            result[source]["completed"].append(row["slug"])
        elif row["status"] == "failed":
            result[source]["failed"][row["slug"]] = row["error"] or ""
        elif row["status"] == "pending":
            result[source]["pending"].append(row["slug"])
    return result


def fetch_progress_mark(
    db: Connection,
    run_id: str,
    source: str,
    slug: str,
    medium: str,
    status: str,
    error: str | None = None,
):
    now = datetime.now(timezone.utc).isoformat() if status != "pending" else None
    db.execute(
        "INSERT OR REPLACE INTO fetch_progress (run_id, source, slug, medium, status, error, fetched_at) "
        "VALUES (?, ?, ?, ?, ?, ?, ?)",
        (run_id, source, slug, medium, status, error, now),
    )
    db.commit()


def fetch_progress_summary(db: Connection, run_id: str) -> dict:
    rows = db.execute(
        "SELECT source, status, COUNT(*) as cnt FROM fetch_progress WHERE run_id=? GROUP BY 1, 2",
        (run_id,),
    ).fetchall()
    result = {}
    for row in rows:
        source = row["source"]
        if source not in result:
            result[source] = {"total": 0, "completed": 0, "failed": 0, "pending": 0}
        cnt = row["cnt"]
        status = row["status"]
        result[source][status] = cnt
        result[source]["total"] += cnt
    return result


def fetch_log_write(
    db: Connection,
    ts: str,
    event: str,
    source: str | None = None,
    medium: str | None = None,
    slug: str | None = None,
    source_id: str | None = None,
    reason: str | None = None,
    latency_ms: float | None = None,
    extra: dict | None = None,
):
    extra_json = json.dumps(extra, ensure_ascii=False) if extra else None
    db.execute(
        "INSERT INTO fetch_logs (ts, event, source, medium, slug, source_id, reason, latency_ms, extra) "
        "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
        (ts, event, source, medium, slug, source_id, reason, latency_ms, extra_json),
    )
    db.commit()


def crawl_state_save(db: Connection, crawler: str, state: dict):
    now = datetime.now(timezone.utc).isoformat()
    state_json = json.dumps(state)
    db.execute(
        "INSERT OR REPLACE INTO crawl_state (crawler, state_json, updated_at) VALUES (?, ?, ?)",
        (crawler, state_json, now),
    )
    db.commit()


def crawl_state_load(db: Connection, crawler: str) -> dict | None:
    row = db.execute(
        "SELECT state_json FROM crawl_state WHERE crawler=?",
        (crawler,),
    ).fetchone()
    if row:
        return json.loads(row["state_json"])
    return None


def crawl_page_save(
    db: Connection,
    source: str,
    medium: str,
    page_num: int,
    data: dict,
):
    now = datetime.now(timezone.utc).isoformat()
    data_json = json.dumps(data, ensure_ascii=False)
    db.execute(
        "INSERT OR REPLACE INTO crawl_pages (source, medium, page_num, data_json, saved_at) "
        "VALUES (?, ?, ?, ?, ?)",
        (source, medium, page_num, data_json, now),
    )
    db.commit()


def seed_entries(db: Connection, entries: list):
    for e in entries:
        db.execute(
            "INSERT OR IGNORE INTO entries (slug, medium) VALUES (?, ?)",
            (e.slug, e.medium),
        )
    db.commit()