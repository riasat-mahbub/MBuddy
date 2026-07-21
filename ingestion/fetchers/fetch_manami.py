import re
from pathlib import Path
from typing import Any

import httpx

from ingestion.base import logger

MANAMI_URL = "https://github.com/manami-project/anime-offline-database/releases/download/2026-27/anime-offline-database-minified.json"
LOCAL_PATH = Path("data/full/anime/manami/anime-offline-database.json")

SOURCE_PATTERNS: dict[str, re.Pattern] = {
    "myanimelist": re.compile(r"myanimelist\.net/anime/(\d+)"),
    "anilist": re.compile(r"anilist\.co/anime/(\d+)"),
    "anidb": re.compile(r"anidb\.net/anime/(\d+)"),
    "kitsu": re.compile(r"kitsu\.(?:app|io)/anime/(\d+)"),
    "anisearch": re.compile(r"anisearch\.com/anime/(\d+)"),
    "livechart": re.compile(r"livechart\.me/anime/(\d+)"),
    "simkl": re.compile(r"simkl\.com/anime/(\d+)"),
    "ann": re.compile(r"animenewsnetwork\.com/encyclopedia/anime\.php\?id=(\d+)"),
}


class ManamiFetcher:
    name = "manami"

    def __init__(self):
        self.data: list[dict[str, Any]] = []

    def download(self) -> list[dict[str, Any]]:
        LOCAL_PATH.parent.mkdir(parents=True, exist_ok=True)
        logger.info(f"Downloading manami-project from {MANAMI_URL}")
        resp = httpx.get(MANAMI_URL, timeout=60.0)
        resp.raise_for_status()
        raw = resp.json()
        self.data = raw.get("data", [])
        with open(LOCAL_PATH, "w", encoding="utf-8") as f:
            import json
            json.dump(raw, f, ensure_ascii=False, indent=2)
        logger.info(f"Downloaded {len(self.data)} entries to {LOCAL_PATH}")
        return self.data

    def load_local(self) -> list[dict[str, Any]]:
        if not LOCAL_PATH.exists():
            return self.download()
        import json
        with open(LOCAL_PATH, encoding="utf-8") as f:
            raw = json.load(f)
        self.data = raw.get("data", [])
        logger.info(f"Loaded {len(self.data)} entries from {LOCAL_PATH}")
        return self.data

    def extract_ids(self, entry: dict) -> dict[str, str]:
        ids: dict[str, str] = {}
        for url in entry.get("sources", []):
            for provider, pattern in SOURCE_PATTERNS.items():
                m = pattern.search(url)
                if m:
                    ids[provider] = m.group(1)
                    break
        return ids

    def find_by_title(self, title: str) -> list[tuple[dict, float]]:
        title_lower = title.lower()
        results: list[tuple[dict, float]] = []
        for entry in self.data:
            if title_lower in entry.get("title", "").lower():
                results.append((entry, 1.0))
                continue
            for syn in entry.get("synonyms", []):
                if title_lower == syn.lower():
                    results.append((entry, 0.95))
                    break
        return results

    def find_by_mal_id(self, mal_id: int) -> dict | None:
        for entry in self.data:
            ids = self.extract_ids(entry)
            if ids.get("myanimelist") == str(mal_id):
                return entry
        return None
