import logging
import sys

from ingestion.seed_entries import SEED_ENTRIES, get_anilist_ids, get_mal_ids, get_mangaupdates_titles
from ingestion.fetch_anilist import AniListFetcher
from ingestion.fetch_jikan import JikanFetcher
from ingestion.fetch_mangaupdates import MangaUpdatesFetcher
from ingestion.fetch_manami import ManamiFetcher

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(name)s] %(levelname)s: %(message)s",
    datefmt="%H:%M:%S",
)
logger = logging.getLogger("fetch_seed_data")


def fetch_all():
    fetchers = {}
    results = {"anilist": 0, "jikan": 0, "mangaupdates": 0, "manami": 0}

    # 1. AniList
    logger.info("=== Fetching from AniList ===")
    fetchers["anilist"] = AniListFetcher()
    for slug, media_id, media_type in get_anilist_ids():
        data = fetchers["anilist"].fetch(slug, media_id, media_type)
        if data:
            results["anilist"] += 1
            logger.info(f"  ✓ {slug} ({media_type})")

    # 2. Jikan / MAL
    logger.info("=== Fetching from Jikan/MAL ===")
    fetchers["jikan"] = JikanFetcher()
    for slug, mal_id, media_type in get_mal_ids():
        data = fetchers["jikan"].fetch(slug, mal_id, media_type)
        if data:
            results["jikan"] += 1
            logger.info(f"  ✓ {slug}")

    # 3. MangaUpdates
    logger.info("=== Fetching from MangaUpdates ===")
    fetchers["mangaupdates"] = MangaUpdatesFetcher()
    for slug, title in get_mangaupdates_titles():
        data = fetchers["mangaupdates"].fetch(slug, title)
        if data:
            results["mangaupdates"] += 1
            logger.info(f"  ✓ {slug}")

    # 4. manami-project
    logger.info("=== Fetching from manami-project ===")
    fetchers["manami"] = ManamiFetcher()
    fetchers["manami"].load_local()
    for entry in SEED_ENTRIES:
        if entry.mal_id:
            found = fetchers["manami"].find_by_mal_id(entry.mal_id)
            if found:
                results["manami"] += 1
                logger.info(f"  ✓ {entry.slug} found in manami (mal_id={entry.mal_id})")

    # Summary
    logger.info("=" * 40)
    logger.info("Fetch complete!")
    for source, count in results.items():
        logger.info(f"  {source}: {count} entries")
    logger.info(f"  Total: {sum(results.values())}")


if __name__ == "__main__":
    fetch_all()
