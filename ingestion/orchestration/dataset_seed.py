import argparse
import asyncio
import logging
import sys

from ingestion.seed_entries import SEED_ENTRIES
from ingestion.fetchers.fetch_anilist import AniListAnimeFetcher, AniListMangaFetcher
from ingestion.fetchers.fetch_kitsu import KitsuAnimeFetcher, KitsuMangaFetcher
from ingestion.fetchers.fetch_mal import MALAnimeFetcher, MALMangaFetcher
from ingestion.fetchers.fetch_mangaupdates import MangaUpdatesFetcher
from ingestion.fetchers.fetch_manami import ManamiFetcher
from ingestion.orchestration.logging_config import setup_stdout_logging

logger = setup_stdout_logging()
_output_dir = "data/discovery"


FETCHER_MAP = {
    "anilist": {"anime": AniListAnimeFetcher, "manga": AniListMangaFetcher},
    "kitsu": {"anime": KitsuAnimeFetcher, "manga": KitsuMangaFetcher},
    "mal": {"anime": MALAnimeFetcher, "manga": MALMangaFetcher},
    "mangaupdates": {"manga": MangaUpdatesFetcher},
}


def _fetcher(source: str, medium: str, **kwargs):
    cls = FETCHER_MAP[source].get(medium)
    if cls is None:
        return None
    return cls(data_dir=_output_dir, **kwargs)


def seed_anilist(medium: str, entries: list = None):
    fetcher = _fetcher("anilist", medium)
    entries = entries or SEED_ENTRIES
    success = 0
    fail = 0
    for e in entries:
        if e.medium != medium or not e.anilist_id:
            continue
        if fetcher.exists(e.slug):
            logger.info(f"  Skipping {e.slug} ({medium}) — already exists")
            continue
        data = fetcher.fetch(e.slug, e.anilist_id)
        if data:
            success += 1
        else:
            mal_entry = next((x for x in SEED_ENTRIES if x.slug == e.slug and x.medium == medium and x.mal_id), None)
            if mal_entry and mal_entry.mal_id:
                logger.info(f"  Trying MAL ID {mal_entry.mal_id} for {e.slug} ({medium})")
                data = fetcher.search_by_mal_id(mal_entry.mal_id)
                if data:
                    fetcher.save_raw(e.slug, data)
                    success += 1
                else:
                    fail += 1
            else:
                fail += 1
    fetcher.client.close()
    return success, fail


async def seed_anilist_async(medium: str, entries: list = None):
    fetcher = _fetcher("anilist", medium, async_mode=True)
    entries = entries or SEED_ENTRIES
    success = 0
    fail = 0
    for e in entries:
        if e.medium != medium or not e.anilist_id:
            continue
        if fetcher.exists(e.slug):
            continue
        data = await fetcher.afetch(e.slug, e.anilist_id)
        if data:
            success += 1
        else:
            fail += 1
    await fetcher.client.aclose()
    return success, fail


def seed_kitsu(medium: str, entries: list = None):
    fetcher = _fetcher("kitsu", medium)
    entries = entries or SEED_ENTRIES
    success = 0
    fail = 0
    for e in entries:
        if e.medium != medium or not e.kitsu_id:
            continue
        if fetcher.exists(e.slug):
            logger.info(f"  Skipping {e.slug} ({medium}) — already exists")
            continue
        data = fetcher.fetch(e.slug, e.kitsu_id)
        if data:
            success += 1
        else:
            fail += 1
    fetcher.client.close()
    return success, fail


async def seed_kitsu_async(medium: str, entries: list = None):
    fetcher = _fetcher("kitsu", medium, async_mode=True)
    if not fetcher:
        return 0, 0
    entries = entries or SEED_ENTRIES
    success = 0
    fail = 0
    for e in entries:
        if e.medium != medium or not e.kitsu_id:
            continue
        if fetcher.exists(e.slug):
            continue
        data = await fetcher.afetch(e.slug, e.kitsu_id)
        if data:
            success += 1
        else:
            fail += 1
    await fetcher.client.aclose()
    return success, fail


def seed_mal(medium: str, client_id: str, entries: list = None):
    fetcher = _fetcher("mal", medium, client_id=client_id)
    entries = entries or SEED_ENTRIES
    success = 0
    fail = 0
    for e in entries:
        if e.medium != medium or not e.mal_id:
            continue
        if fetcher.exists(e.slug):
            logger.info(f"  Skipping {e.slug} ({medium}) — already exists")
            continue
        data = fetcher.fetch(e.slug, e.mal_id)
        if data:
            success += 1
        else:
            fail += 1
    fetcher.client.close()
    return success, fail


def seed_mangaupdates(entries: list = None):
    fetcher = MangaUpdatesFetcher(data_dir=_output_dir)
    entries = entries or SEED_ENTRIES
    success = 0
    fail = 0
    for e in entries:
        if e.medium != "manga" or not e.mangaupdates_title:
            continue
        if fetcher.exists(e.slug):
            logger.info(f"  Skipping {e.slug} — already exists")
            continue
        data = fetcher.fetch(e.slug, e.mangaupdates_title)
        if data:
            success += 1
        else:
            fail += 1
    fetcher.client.close()
    return success, fail


def seed_manami():
    fetcher = ManamiFetcher()
    if not fetcher.data:
        fetcher.load_local()
    logger.info(f"manami-project: {len(fetcher.data)} entries loaded")
    return len(fetcher.data), 0


def seed_all(client_id: str = None):
    total = {"success": 0, "fail": 0}

    for medium in ("anime", "manga"):
        s, f = seed_anilist(medium)
        total["success"] += s
        total["fail"] += f
        logger.info(f"AniList ({medium}): {s} ok, {f} failed")

    for medium in ("anime", "manga"):
        s, f = seed_kitsu(medium)
        total["success"] += s
        total["fail"] += f
        logger.info(f"Kitsu ({medium}): {s} ok, {f} failed")

    if client_id:
        for medium in ("anime", "manga"):
            s, f = seed_mal(medium, client_id)
            total["success"] += s
            total["fail"] += f
            logger.info(f"MAL ({medium}): {s} ok, {f} failed")

    s, f = seed_mangaupdates()
    total["success"] += s
    total["fail"] += f
    logger.info(f"MangaUpdates: {s} ok, {f} failed")

    s, f = seed_manami()
    total["success"] += s
    total["fail"] += f

    logger.info(f"Total: {total['success']} ok, {total['fail']} failed")
    return total


def main():
    parser = argparse.ArgumentParser(description="Seed dataset from a source")
    parser.add_argument("source", nargs="?", default="all",
                        choices=["anilist", "kitsu", "mal", "mangaupdates", "manami", "all"])
    parser.add_argument("--medium", choices=["anime", "manga"], default=None,
                        help="Medium to fetch (required for multi-medium sources)")
    parser.add_argument("--client-id", default=None,
                        help="MAL API v2 client ID (required for mal)")
    parser.add_argument("--sweep-dir", default=None,
                        help="Output directory (default: data/discovery for seed, data/full for build)")
    args = parser.parse_args()

    global _output_dir
    if args.sweep_dir:
        _output_dir = args.sweep_dir

    if args.source == "all":
        seed_all(client_id=args.client_id)
        return

    if args.source == "mangaupdates":
        seed_mangaupdates()
    elif args.source == "manami":
        seed_manami()
    elif args.source in ("anilist", "kitsu", "mal"):
        if not args.medium:
            logger.error(f"--medium is required for {args.source}")
            sys.exit(1)
        if args.source == "mal" and not args.client_id:
            logger.error("--client-id is required for mal")
            sys.exit(1)
        if args.source == "anilist":
            seed_anilist(args.medium)
        elif args.source == "kitsu":
            seed_kitsu(args.medium)
        elif args.source == "mal":
            seed_mal(args.medium, args.client_id)


if __name__ == "__main__":
    main()
