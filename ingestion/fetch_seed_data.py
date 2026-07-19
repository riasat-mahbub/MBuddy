import logging
import sys

from ingestion.seed_entries import SEED_ENTRIES, get_anilist_ids, get_mal_ids, get_mangaupdates_titles
from ingestion.fetch_anilist import AniListFetcher
from ingestion.fetch_jikan import JikanFetcher
from ingestion.fetch_mangaupdates import MangaUpdatesFetcher
from ingestion.fetch_manami import ManamiFetcher
from ingestion.fetch_kitsu import KitsuFetcher
from ingestion.fetch_mal import MALFetcher

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(name)s] %(levelname)s: %(message)s",
    datefmt="%H:%M:%S",
)
logger = logging.getLogger("fetch_seed_data")


def fetch_all():
    fetchers = {}
    results = {"anilist": 0, "jikan": 0, "mangaupdates": 0, "manami": 0, "kitsu": 0, "mal": 0}
    failures = {"anilist": 0, "jikan": 0, "mangaupdates": 0, "kitsu": 0, "mal": 0}

    # 1. AniList
    logger.info("=== Fetching from AniList ===")
    fetchers["anilist"] = AniListFetcher()
    for slug, media_id, media_type in get_anilist_ids():
        data = fetchers["anilist"].fetch(slug, media_id, media_type)
        if data:
            results["anilist"] += 1
            logger.info(f"  ✓ {slug} ({media_type})")
        else:
            # Fallback: search by MAL ID
            mal_entry = next((e for e in SEED_ENTRIES if e.slug == slug and e.medium == media_type and e.mal_id), None)
            if mal_entry and mal_entry.mal_id:
                logger.info(f"  Trying MAL ID {mal_entry.mal_id} for {slug} ({media_type})")
                data = fetchers["anilist"].search_by_mal_id(mal_entry.mal_id, media_type)
                if data:
                    file_slug = f"{slug}_{media_type}"
                    fetchers["anilist"].save_raw(file_slug, data)
                    results["anilist"] += 1
                    logger.info(f"  ✓ {slug} ({media_type}) via MAL ID")
                else:
                    failures["anilist"] += 1
                    logger.warning(f"  ✗ {slug} ({media_type}) - no AniList ID found")
            else:
                failures["anilist"] += 1

    # 2. Jikan / MAL
    logger.info("=== Fetching from Jikan/MAL ===")
    fetchers["jikan"] = JikanFetcher()
    for slug, mal_id, media_type in get_mal_ids():
        data = fetchers["jikan"].fetch(slug, mal_id, media_type)
        if data:
            results["jikan"] += 1
            logger.info(f"  ✓ {slug} ({media_type})")
        else:
            failures["jikan"] += 1
            logger.warning(f"  ✗ {slug} ({media_type})")

    # 3. MangaUpdates
    logger.info("=== Fetching from MangaUpdates ===")
    fetchers["mangaupdates"] = MangaUpdatesFetcher()
    for slug, title in get_mangaupdates_titles():
        data = fetchers["mangaupdates"].fetch(slug, title)
        if data:
            results["mangaupdates"] += 1
            logger.info(f"  ✓ {slug}")
        else:
            failures["mangaupdates"] += 1
            logger.warning(f"  ✗ {slug}")

    # 4. manami-project
    logger.info("=== Fetching from manami-project ===")
    try:
        fetchers["manami"] = ManamiFetcher()
        fetchers["manami"].load_local()
        for entry in SEED_ENTRIES:
            if entry.mal_id:
                found = fetchers["manami"].find_by_mal_id(entry.mal_id)
                if found:
                    results["manami"] += 1
                    logger.info(f"  ✓ {entry.slug} ({entry.medium}) found in manami (mal_id={entry.mal_id})")
                # Also extract and save IDs for this entry
        logger.info(f"  manami-project: {results['manami']} entries matched from {len(fetchers['manami'].data)} total")
    except Exception as e:
        logger.error(f"  manami-project failed: {e}")

    # 5. Kitsu (via MAL ID lookup)
    logger.info("=== Fetching from Kitsu ===")
    try:
        fetchers["kitsu"] = KitsuFetcher()
        for slug, mal_id, media_type in get_mal_ids():
            data = fetchers["kitsu"].fetch_by_mal_id(mal_id, media_type)
            if data:
                file_slug = f"{slug}_{media_type}"
                fetchers["kitsu"].save_raw(file_slug, data)
                results["kitsu"] += 1
                logger.info(f"  ✓ {slug} ({media_type})")
            else:
                logger.info(f"  Trying title search for {slug} ({media_type})")
                entry = next((e for e in SEED_ENTRIES if e.slug == slug and e.medium == media_type), None)
                if entry:
                    data = fetchers["kitsu"].search(entry.name, media_type)
                    if data:
                        file_slug = f"{slug}_{media_type}"
                        fetchers["kitsu"].save_raw(file_slug, data)
                        results["kitsu"] += 1
                        logger.info(f"  ✓ {slug} ({media_type}) via title search")
                    else:
                        failures["kitsu"] += 1
                        logger.warning(f"  ✗ {slug} ({media_type})")
    except Exception as e:
        logger.error(f"  Kitsu fetching failed: {e}")

    # 6. MAL API v2
    logger.info("=== Fetching from MAL API v2 ===")
    try:
        fetchers["mal"] = MALFetcher()
        for slug, mal_id, media_type in get_mal_ids():
            data = fetchers["mal"].fetch(slug, mal_id, media_type)
            if data:
                results["mal"] += 1
                logger.info(f"  ✓ {slug} ({media_type})")
            else:
                failures["mal"] += 1
                logger.warning(f"  ✗ {slug} ({media_type})")
    except Exception as e:
        logger.error(f"  MAL fetching failed: {e}")

    # Summary
    logger.info("=" * 40)
    logger.info("Fetch complete!")
    for source, count in results.items():
        logger.info(f"  {source}: {count} entries")
    logger.info(f"  Failures: {failures}")
    logger.info(f"  Total succeeded: {sum(results.values())}")


if __name__ == "__main__":
    fetch_all()
