import logging

from ingestion.database import ensure_schema, get_db, raw_exists, raw_save
from ingestion.fetchers.fetch_anilist import AniListAnimeFetcher, AniListMangaFetcher
from ingestion.fetchers.fetch_kitsu import KitsuAnimeFetcher, KitsuMangaFetcher
from ingestion.fetchers.fetch_mal import MALAnimeFetcher, MALMangaFetcher
from ingestion.fetchers.fetch_mangaupdates import MangaUpdatesFetcher
from ingestion.fetchers.fetch_manami import ManamiFetcher
from legacy.ingestion.logging_config import setup_stdout_logging
from legacy.ingestion.seed_entries import SEED_ENTRIES

logger = setup_stdout_logging()


def seed_anilist(medium, *, entries=None, db_path=None):
    db = get_db(db_path)
    ensure_schema(db)
    fetcher = AniListAnimeFetcher() if medium == "anime" else AniListMangaFetcher()
    entries = entries or SEED_ENTRIES
    success = 0
    fail = 0
    for e in entries:
        if e.medium != medium or not e.anilist_id:
            continue
        if raw_exists(db, "anilist", medium, e.slug):
            logger.info(f"  Skipping {e.slug} ({medium}) — already exists")
            continue
        data = fetcher.fetch_by_id(e.anilist_id)
        if data:
            raw_save(db, "anilist", medium, e.slug, data)
            success += 1
        elif e.mal_id:
            logger.info(f"  Trying MAL ID {e.mal_id} for {e.slug} ({medium})")
            data = fetcher.search_by_mal_id(e.mal_id)
            if data:
                raw_save(db, "anilist", medium, e.slug, data)
                success += 1
            else:
                fail += 1
        else:
            fail += 1
    fetcher.close()
    db.close()
    return success, fail


async def seed_anilist_async(medium, *, entries=None, db_path=None):
    db = get_db(db_path)
    ensure_schema(db)
    fetcher = AniListAnimeFetcher(async_mode=True) if medium == "anime" else AniListMangaFetcher(async_mode=True)
    entries = entries or SEED_ENTRIES
    success = 0
    fail = 0
    for e in entries:
        if e.medium != medium or not e.anilist_id:
            continue
        if raw_exists(db, "anilist", medium, e.slug):
            continue
        data = await fetcher.afetch_by_id(e.anilist_id)
        if data:
            raw_save(db, "anilist", medium, e.slug, data)
            success += 1
        elif e.mal_id:
            logger.info(f"  Trying MAL ID {e.mal_id} for {e.slug} ({medium}) (async)")
            data = await fetcher.asearch_by_mal_id(e.mal_id)
            if data:
                raw_save(db, "anilist", medium, e.slug, data)
                success += 1
            else:
                fail += 1
        else:
            fail += 1
    await fetcher.aclose()
    db.close()
    return success, fail


def seed_kitsu(medium, *, entries=None, db_path=None):
    db = get_db(db_path)
    ensure_schema(db)
    fetcher = KitsuAnimeFetcher() if medium == "anime" else KitsuMangaFetcher()
    entries = entries or SEED_ENTRIES
    success = 0
    fail = 0
    for e in entries:
        if e.medium != medium or not e.kitsu_id:
            continue
        if raw_exists(db, "kitsu", medium, e.slug):
            logger.info(f"  Skipping {e.slug} ({medium}) — already exists")
            continue
        data = fetcher.full_fetch(e.kitsu_id)
        if data:
            raw_save(db, "kitsu", medium, e.slug, data)
            success += 1
        else:
            fail += 1
    fetcher.close()
    db.close()
    return success, fail


async def seed_kitsu_async(medium, *, entries=None, db_path=None):
    db = get_db(db_path)
    ensure_schema(db)
    fetcher = KitsuAnimeFetcher(async_mode=True) if medium == "anime" else KitsuMangaFetcher(async_mode=True)
    entries = entries or SEED_ENTRIES
    success = 0
    fail = 0
    for e in entries:
        if e.medium != medium or not e.kitsu_id:
            continue
        if raw_exists(db, "kitsu", medium, e.slug):
            continue
        data = await fetcher.afull_fetch(e.kitsu_id)
        if data:
            raw_save(db, "kitsu", medium, e.slug, data)
            success += 1
        else:
            fail += 1
    await fetcher.aclose()
    db.close()
    return success, fail


def seed_mal(medium, *, client_id, entries=None, db_path=None):
    db = get_db(db_path)
    ensure_schema(db)
    fetcher = MALAnimeFetcher(client_id) if medium == "anime" else MALMangaFetcher(client_id)
    entries = entries or SEED_ENTRIES
    success = 0
    fail = 0
    for e in entries:
        if e.medium != medium or not e.mal_id:
            continue
        if raw_exists(db, "mal", medium, e.slug):
            logger.info(f"  Skipping {e.slug} ({medium}) — already exists")
            continue
        data = fetcher.fetch(e.mal_id)
        if data:
            raw_save(db, "mal", medium, e.slug, data)
            success += 1
        else:
            fail += 1
    fetcher.close()
    db.close()
    return success, fail


def seed_mangaupdates(*, entries=None, db_path=None):
    db = get_db(db_path)
    ensure_schema(db)
    fetcher = MangaUpdatesFetcher()
    entries = entries or SEED_ENTRIES
    success = 0
    fail = 0
    for e in entries:
        if e.medium != "manga" or not e.mangaupdates_title:
            continue
        if raw_exists(db, "mangaupdates", "manga", e.slug):
            logger.info(f"  Skipping {e.slug} — already exists")
            continue
        data = fetcher.fetch_by_title(e.mangaupdates_title)
        if data:
            raw_save(db, "mangaupdates", "manga", e.slug, data)
            success += 1
        else:
            fail += 1
    fetcher.close()
    db.close()
    return success, fail


def seed_manami():
    fetcher = ManamiFetcher()
    if not fetcher.data:
        fetcher.load_local()
    logger.info(f"manami-project: {len(fetcher.data)} entries loaded")
    return len(fetcher.data), 0


def seed_all(*, client_id=None, db_path=None):
    total = {"success": 0, "fail": 0}

    for medium in ("anime", "manga"):
        s, f = seed_anilist(medium, db_path=db_path)
        total["success"] += s
        total["fail"] += f
        logger.info(f"AniList ({medium}): {s} ok, {f} failed")

    for medium in ("anime", "manga"):
        s, f = seed_kitsu(medium, db_path=db_path)
        total["success"] += s
        total["fail"] += f
        logger.info(f"Kitsu ({medium}): {s} ok, {f} failed")

    if client_id:
        for medium in ("anime", "manga"):
            s, f = seed_mal(medium, client_id=client_id, db_path=db_path)
            total["success"] += s
            total["fail"] += f
            logger.info(f"MAL ({medium}): {s} ok, {f} failed")

    s, f = seed_mangaupdates(db_path=db_path)
    total["success"] += s
    total["fail"] += f
    logger.info(f"MangaUpdates: {s} ok, {f} failed")

    s, f = seed_manami()
    total["success"] += s
    total["fail"] += f

    logger.info(f"Total: {total['success']} ok, {total['fail']} failed")
    return total
