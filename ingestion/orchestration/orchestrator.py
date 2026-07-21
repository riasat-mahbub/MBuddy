import asyncio
import json
import logging
import signal
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from ingestion.seed_entries import SEED_ENTRIES, SeedEntry
from ingestion.orchestration.logging_config import StructuredLogger

logger = logging.getLogger("orchestrator")

FETCHER_CACHE: dict[str, Any] = {}

def _get_fetcher_class(source: str, medium: str):
    key = f"{source}/{medium}"
    if key not in FETCHER_CACHE:
        if source == "anilist":
            from ingestion.fetchers.fetch_anilist import AniListAnimeFetcher, AniListMangaFetcher
            FETCHER_CACHE[key] = {"anime": AniListAnimeFetcher, "manga": AniListMangaFetcher}[medium]
        elif source == "kitsu":
            from ingestion.fetchers.fetch_kitsu import KitsuAnimeFetcher, KitsuMangaFetcher
            FETCHER_CACHE[key] = {"anime": KitsuAnimeFetcher, "manga": KitsuMangaFetcher}[medium]
        elif source == "mal":
            from ingestion.fetchers.fetch_mal import MALAnimeFetcher, MALMangaFetcher
            FETCHER_CACHE[key] = {"anime": MALAnimeFetcher, "manga": MALMangaFetcher}[medium]
        elif source == "mangaupdates":
            if medium != "manga":
                return None
            from ingestion.fetchers.fetch_mangaupdates import MangaUpdatesFetcher
            FETCHER_CACHE[key] = MangaUpdatesFetcher
        elif source == "manami":
            from ingestion.fetchers.fetch_manami import ManamiFetcher
            FETCHER_CACHE[key] = ManamiFetcher
    return FETCHER_CACHE.get(key)


def _entry_id(entry: SeedEntry, source: str) -> Any:
    if source == "anilist":
        return entry.anilist_id
    elif source == "kitsu":
        return entry.kitsu_id
    elif source == "mal":
        return entry.mal_id
    elif source == "mangaupdates":
        return entry.mangaupdates_title
    return None


class ProgressTracker:
    def __init__(self, log_dir: str | Path):
        self.log_dir = Path(log_dir)
        self.log_dir.mkdir(parents=True, exist_ok=True)
        self.progress_path = self.log_dir / "progress.json"
        self.state: dict[str, Any] = {
            "run_id": datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S"),
            "started_at": datetime.now(timezone.utc).isoformat(),
            "last_updated": None,
            "entries": {},
        }

    def load(self):
        if self.progress_path.exists():
            with open(self.progress_path) as f:
                self.state = json.load(f)
            logger.info(f"Resumed progress from {self.progress_path}")

    def flush(self):
        self.state["last_updated"] = datetime.now(timezone.utc).isoformat()
        with open(self.progress_path, "w") as f:
            json.dump(self.state, f, indent=2, ensure_ascii=False)

    def init_source(self, source: str, slugs: list[str]):
        key = source
        if key not in self.state["entries"]:
            self.state["entries"][key] = {
                "completed": [],
                "failed": {},
                "pending": list(slugs),
            }
        else:
            pending = self.state["entries"][key]["pending"]
            completed = set(self.state["entries"][key]["completed"])
            for slug in list(pending):
                if slug in completed:
                    pending.remove(slug)

    def is_complete(self, source: str, slug: str) -> bool:
        return slug in self.state["entries"].get(source, {}).get("completed", [])

    def is_failed(self, source: str, slug: str) -> bool:
        return slug in self.state["entries"].get(source, {}).get("failed", {})

    def mark_complete(self, source: str, slug: str):
        entry = self.state["entries"].setdefault(source, {"completed": [], "failed": {}, "pending": []})
        if slug not in entry["completed"]:
            entry["completed"].append(slug)
        entry["failed"].pop(slug, None)
        if slug in entry["pending"]:
            entry["pending"].remove(slug)

    def mark_failed(self, source: str, slug: str, reason: str):
        entry = self.state["entries"].setdefault(source, {"completed": [], "failed": {}, "pending": []})
        entry["failed"][slug] = reason
        if slug in entry["pending"]:
            entry["pending"].remove(slug)

    def summary(self) -> dict:
        return {
            s: {
                "total": len(e["completed"]) + len(e["failed"]) + len(e["pending"]),
                "completed": len(e["completed"]),
                "failed": len(e["failed"]),
                "pending": len(e["pending"]),
            }
            for s, e in self.state["entries"].items()
        }


class FetchOrchestrator:
    def __init__(
        self,
        medium: str,
        sources: list[str],
        output_dir: str = "data/full",
        client_id: str | None = None,
        entries: list[SeedEntry] | None = None,
        log_dir: str | None = None,
        resume: bool = False,
        concurrency: int = 1,
    ):
        self.medium = medium
        self.sources = sources
        self.output_dir = output_dir
        self.client_id = client_id
        self.entries = entries or SEED_ENTRIES
        self.concurrency = concurrency
        self._shutdown = False

        run_id = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S")
        self.log_dir = Path(log_dir or f"data/logs/{run_id}")
        self.structured_log = StructuredLogger(self.log_dir)
        self.tracker = ProgressTracker(self.log_dir)

        if resume:
            self.tracker.load()

        signal.signal(signal.SIGINT, self._handle_sig)
        signal.signal(signal.SIGTERM, self._handle_sig)

    def _handle_sig(self, signum, frame):
        sig_name = "SIGINT" if signum == signal.SIGINT else "SIGTERM"
        logger.warning(f"Received {sig_name}, shutting down gracefully...")
        self._shutdown = True
        self.tracker.flush()
        self.structured_log.log("shutdown", signal=sig_name)
        self.structured_log.close()

    def _entries_for_source(self, source: str) -> list[tuple[str, Any]]:
        result = []
        for entry in self.entries:
            if entry.medium != self.medium:
                continue
            eid = _entry_id(entry, source)
            if eid is not None:
                result.append((entry.slug, eid, entry))
        return result

    def _build_fetcher(self, source: str, async_mode: bool = False):
        cls = _get_fetcher_class(source, self.medium)
        if cls is None:
            return None
        kwargs: dict[str, Any] = {"data_dir": self.output_dir}
        if async_mode:
            kwargs["async_mode"] = True
        if source == "mal":
            if not self.client_id:
                logger.error("--client-id required for mal")
                return None
            kwargs["client_id"] = self.client_id
        return cls(**kwargs)

    def _report_summary(self):
        summary = self.tracker.summary()
        total_ok = sum(s["completed"] for s in summary.values())
        total_fail = sum(s["failed"] for s in summary.values())
        self.structured_log.log("run_end", medium=self.medium, sources=self.sources, summary=summary)
        print(f"\n{'='*50}")
        print(f"Fetch complete for {self.medium} — {total_ok} ok, {total_fail} failed")
        for src, s in summary.items():
            print(f"  {src}: {s['completed']}/{s['total']} ({s['failed']} failed)")
        failed_detail = {
            s: e["failed"] for s, e in self.tracker.state["entries"].items() if e["failed"]
        }
        if failed_detail:
            resume_cmd = (
                f"python -m ingestion.build_dataset --medium {self.medium}"
                f" --sources {','.join(self.sources)} --resume"
            )
            print(f"\nResume with: {resume_cmd}")
        return summary

    def _anilist_mal_fallback(self, fetcher, slug: str, medium: str) -> dict | None:
        mal_entry = next(
            (e for e in self.entries if e.slug == slug and e.medium == medium and e.mal_id),
            None,
        )
        if mal_entry and mal_entry.mal_id:
            logger.info(f"  Trying MAL ID {mal_entry.mal_id} for {slug}")
            return fetcher.search_by_mal_id(mal_entry.mal_id)
        return None

    async def _anilist_mal_fallback_async(self, fetcher, slug: str, medium: str) -> dict | None:
        mal_entry = next(
            (e for e in self.entries if e.slug == slug and e.medium == medium and e.mal_id),
            None,
        )
        if mal_entry and mal_entry.mal_id:
            logger.info(f"  Trying MAL ID {mal_entry.mal_id} for {slug} (async)")
            return await fetcher.asearch_by_mal_id(mal_entry.mal_id)
        return None

    def run(self):
        self.structured_log.log("run_start", medium=self.medium, sources=self.sources)
        for source in self.sources:
            if self._shutdown:
                break
            entries = self._entries_for_source(source)
            if not entries:
                continue
            self.tracker.init_source(source, [e[0] for e in entries])

            fetcher = self._build_fetcher(source)
            if fetcher is None:
                continue

            for slug, eid, entry in entries:
                if self._shutdown:
                    break
                if self.tracker.is_complete(source, slug):
                    logger.info(f"  [{source}] {slug} — already completed")
                    continue
                if self.tracker.is_failed(source, slug):
                    logger.info(f"  [{source}] {slug} — retrying (previously failed)")

                self.structured_log.log("fetch_start", source=source, medium=self.medium, slug=slug, source_id=str(eid))
                data = fetcher.fetch(slug, eid)

                if data is None and source == "anilist":
                    data = self._anilist_mal_fallback(fetcher, slug, self.medium)
                    if data:
                        fetcher.save_raw(slug, data)

                if data:
                    self.tracker.mark_complete(source, slug)
                    self.structured_log.log("fetch_ok", source=source, slug=slug)
                    logger.info(f"  [{source}] ✓ {slug}")
                else:
                    reason = getattr(fetcher, "_last_error", None) or "Unknown error"
                    self.tracker.mark_failed(source, slug, reason)
                    self.structured_log.log("fetch_fail", source=source, slug=slug, reason=reason)
                    logger.warning(f"  [{source}] ✗ {slug}: {reason}")

                self.tracker.flush()

            fetcher.client.close()
            self.tracker.flush()

        summary = self._report_summary()
        self.structured_log.close()
        return summary

    async def arun(self):
        self.structured_log.log("run_start", medium=self.medium, sources=self.sources, async_mode=True)
        for source in self.sources:
            if self._shutdown:
                break
            entries = self._entries_for_source(source)
            if not entries:
                continue
            self.tracker.init_source(source, [e[0] for e in entries])

            fetcher = self._build_fetcher(source, async_mode=True)
            if fetcher is None:
                continue

            sem = asyncio.Semaphore(self.concurrency)

            async def fetch_one(slug: str, eid: Any, entry: SeedEntry) -> tuple[str, bool, str | None]:
                async with sem:
                    if self._shutdown:
                        return slug, False, "shutdown"
                    self.structured_log.log("fetch_start", source=source, medium=self.medium, slug=slug, source_id=str(eid))
                    data = await fetcher.afetch(slug, eid)
                    if data is None and source == "anilist":
                        data = await self._anilist_mal_fallback_async(fetcher, slug, self.medium)
                        if data:
                            fetcher.save_raw(slug, data)
                    if data:
                        return slug, True, None
                    reason = getattr(fetcher, "_last_error", None) or "Unknown error"
                    return slug, False, reason

            pending_tasks = {}
            for slug, eid, entry in entries:
                if self.tracker.is_complete(source, slug):
                    logger.info(f"  [{source}] {slug} — already completed")
                    continue
                if self.tracker.is_failed(source, slug):
                    logger.info(f"  [{source}] {slug} — retrying (previously failed)")
                if self._shutdown:
                    break
                task = asyncio.ensure_future(fetch_one(slug, eid, entry))
                pending_tasks[task] = (slug, eid)

            while pending_tasks and not self._shutdown:
                done, pending_tasks = await asyncio.wait(
                    pending_tasks, return_when=asyncio.FIRST_COMPLETED,
                )
                for task in done:
                    slug, ok, reason = task.result()
                    if ok:
                        self.tracker.mark_complete(source, slug)
                        self.structured_log.log("fetch_ok", source=source, slug=slug)
                        logger.info(f"  [{source}] ✓ {slug}")
                    else:
                        self.tracker.mark_failed(source, slug, reason or "Unknown error")
                        self.structured_log.log("fetch_fail", source=source, slug=slug, reason=reason)
                        logger.warning(f"  [{source}] ✗ {slug}: {reason}")
                    self.tracker.flush()

            await fetcher.client.aclose()
            self.tracker.flush()

        summary = self._report_summary()
        self.structured_log.close()
        return summary
