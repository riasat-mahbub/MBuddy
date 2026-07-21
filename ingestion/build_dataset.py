import asyncio
import logging
import sys

from ingestion.seed_entries import SEED_ENTRIES
from ingestion.fetch_anilist import AniListAnimeFetcher, AniListMangaFetcher
from ingestion.fetch_kitsu import KitsuAnimeFetcher, KitsuMangaFetcher
from ingestion.fetch_mal import MALAnimeFetcher, MALMangaFetcher
from ingestion.fetch_mangaupdates import MangaUpdatesFetcher

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(name)s] %(levelname)s: %(message)s",
    datefmt="%H:%M:%S",
)
logger = logging.getLogger("build_dataset")


FETCHER_CLASSES = {
    "anilist": {"anime": AniListAnimeFetcher, "manga": AniListMangaFetcher},
    "kitsu": {"anime": KitsuAnimeFetcher, "manga": KitsuMangaFetcher},
    "mal": {"anime": MALAnimeFetcher, "manga": MALMangaFetcher},
    "mangaupdates": {"manga": MangaUpdatesFetcher},
}


def _entry_id(entry, source: str) -> int | str | None:
    if source == "anilist":
        return entry.anilist_id
    if source == "kitsu":
        return entry.kitsu_id
    if source == "mal":
        return entry.mal_id
    if source == "mangaupdates":
        return entry.mangaupdates_title
    return None


def build_medium(medium: str, sources: list[str], client_id: str = None,
                 entries: list = None, skip_existing: bool = True) -> dict:
    entries = entries or SEED_ENTRIES
    results = {}
    for source in sources:
        cls_map = FETCHER_CLASSES.get(source)
        if not cls_map or medium not in cls_map:
            logger.warning(f"No fetcher for {source}/{medium}")
            continue
        cls = cls_map[medium]
        kwargs = {}
        if source == "mal":
            if not client_id:
                logger.error("--client-id required for mal")
                continue
            kwargs["client_id"] = client_id
        fetcher = cls(**kwargs)
        success = 0
        fail = 0
        for entry in entries:
            if entry.medium != medium:
                continue
            eid = _entry_id(entry, source)
            if eid is None:
                continue
            if skip_existing and fetcher.exists(entry.slug):
                continue
            data = fetcher.fetch(entry.slug, eid)
            if data:
                success += 1
            else:
                fail += 1
        fetcher.client.close()
        results[source] = {"success": success, "fail": fail}
        logger.info(f"  {source}/{medium}: {success} ok, {fail} failed")
    return results


async def build_medium_async(medium: str, sources: list[str], client_id: str = None,
                              entries: list = None, skip_existing: bool = True) -> dict:
    entries = entries or SEED_ENTRIES
    results = {}
    for source in sources:
        cls_map = FETCHER_CLASSES.get(source)
        if not cls_map or medium not in cls_map:
            logger.warning(f"No fetcher for {source}/{medium}")
            continue
        cls = cls_map[medium]
        kwargs = {"async_mode": True}
        if source == "mal":
            if not client_id:
                logger.error("--client-id required for mal")
                continue
            kwargs["client_id"] = client_id
        fetcher = cls(**kwargs)
        success = 0
        fail = 0
        for entry in entries:
            if entry.medium != medium:
                continue
            eid = _entry_id(entry, source)
            if eid is None:
                continue
            if skip_existing and fetcher.exists(entry.slug):
                continue
            data = await fetcher.afetch(entry.slug, eid)
            if data:
                success += 1
            else:
                fail += 1
        await fetcher.client.aclose()
        results[source] = {"success": success, "fail": fail}
        logger.info(f"  {source}/{medium}: {success} ok, {fail} failed")
    return results


def main():
    import argparse
    parser = argparse.ArgumentParser(description="Build dataset from multiple sources")
    parser.add_argument("--medium", choices=["anime", "manga"], required=True)
    parser.add_argument("--sources", default="anilist,kitsu,mal,mangaupdates",
                        help="Comma-separated source list")
    parser.add_argument("--client-id", default=None,
                        help="MAL API v2 client ID")
    parser.add_argument("--async", dest="use_async", action="store_true",
                        help="Use async fetchers")
    parser.add_argument("--no-skip", dest="skip_existing", action="store_false",
                        help="Re-fetch even if file exists")
    args = parser.parse_args()

    sources = [s.strip() for s in args.sources.split(",")]
    if args.use_async:
        results = asyncio.run(build_medium_async(
            args.medium, sources, client_id=args.client_id,
            skip_existing=args.skip_existing,
        ))
    else:
        results = build_medium(
            args.medium, sources, client_id=args.client_id,
            skip_existing=args.skip_existing,
        )

    total_s = sum(r["success"] for r in results.values())
    total_f = sum(r["fail"] for r in results.values())
    print(f"\n{'='*50}")
    print(f"Dataset build complete for {args.medium}")
    print(f"Total: {total_s} ok, {total_f} failed")
    for src, r in results.items():
        print(f"  {src}: {r['success']}/{r['success'] + r['fail']}")


if __name__ == "__main__":
    main()
