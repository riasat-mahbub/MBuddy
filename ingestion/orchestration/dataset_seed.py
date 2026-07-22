import logging

from ingestion.seed_entries import SEED_ENTRIES
from ingestion.fetchers.fetch_anilist import AniListAnimeFetcher, AniListMangaFetcher
from ingestion.fetchers.fetch_kitsu import KitsuAnimeFetcher, KitsuMangaFetcher
from ingestion.fetchers.fetch_mal import MALAnimeFetcher, MALMangaFetcher
from ingestion.fetchers.fetch_mangaupdates import MangaUpdatesFetcher
from ingestion.fetchers.fetch_manami import ManamiFetcher
from ingestion.orchestration.logging_config import setup_stdout_logging

logger = setup_stdout_logging()


FETCHER_MAP = {
    "anilist": {"anime": AniListAnimeFetcher, "manga": AniListMangaFetcher},
    "kitsu": {"anime": KitsuAnimeFetcher, "manga": KitsuMangaFetcher},
    "mal": {"anime": MALAnimeFetcher, "manga": MALMangaFetcher},
    "mangaupdates": {"manga": MangaUpdatesFetcher},
}


def _fetcher(source, medium, *, data_dir="data/discovery", db_path=None, **kwargs):
    cls = FETCHER_MAP[source].get(medium)
    if cls is None:
        return None
    kwargs.setdefault("data_dir", data_dir)
    if db_path:
        kwargs["db_path"] = db_path
    return cls(**kwargs)


def seed_anilist(medium, *, entries=None, data_dir="data/discovery", db_path=None):
    fetcher = _fetcher("anilist", medium, data_dir=data_dir, db_path=db_path)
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
            mal_entry = next(
                (x for x in SEED_ENTRIES if x.slug == e.slug and x.medium == medium and x.mal_id),
                None,
            )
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


async def seed_anilist_async(medium, *, entries=None, data_dir="data/discovery", db_path=None):
    fetcher = _fetcher("anilist", medium, data_dir=data_dir, db_path=db_path, async_mode=True)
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
            mal_entry = next(
                (x for x in SEED_ENTRIES if x.slug == e.slug and x.medium == medium and x.mal_id),
                None,
            )
            if mal_entry and mal_entry.mal_id:
                logger.info(f"  Trying MAL ID {mal_entry.mal_id} for {e.slug} ({medium}) (async)")
                data = await fetcher.asearch_by_mal_id(mal_entry.mal_id)
                if data:
                    fetcher.save_raw(e.slug, data)
                    success += 1
                else:
                    fail += 1
            else:
                fail += 1
    await fetcher.client.aclose()
    return success, fail


def seed_kitsu(medium, *, entries=None, data_dir="data/discovery", db_path=None):
    fetcher = _fetcher("kitsu", medium, data_dir=data_dir, db_path=db_path)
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


async def seed_kitsu_async(medium, *, entries=None, data_dir="data/discovery", db_path=None):
    fetcher = _fetcher("kitsu", medium, data_dir=data_dir, db_path=db_path, async_mode=True)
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


def seed_mal(medium, *, client_id, entries=None, data_dir="data/discovery", db_path=None):
    fetcher = _fetcher("mal", medium, data_dir=data_dir, db_path=db_path, client_id=client_id)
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


def seed_mangaupdates(*, entries=None, data_dir="data/discovery", db_path=None):
    fetcher = MangaUpdatesFetcher(data_dir=data_dir, db_path=db_path)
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


def seed_manami(*, data_dir="data/discovery"):
    fetcher = ManamiFetcher()
    if not fetcher.data:
        fetcher.load_local()
    logger.info(f"manami-project: {len(fetcher.data)} entries loaded")
    return len(fetcher.data), 0


def seed_all(*, client_id=None, data_dir="data/discovery", db_path=None):
    total = {"success": 0, "fail": 0}

    for medium in ("anime", "manga"):
        s, f = seed_anilist(medium, data_dir=data_dir, db_path=db_path)
        total["success"] += s
        total["fail"] += f
        logger.info(f"AniList ({medium}): {s} ok, {f} failed")

    for medium in ("anime", "manga"):
        s, f = seed_kitsu(medium, data_dir=data_dir, db_path=db_path)
        total["success"] += s
        total["fail"] += f
        logger.info(f"Kitsu ({medium}): {s} ok, {f} failed")

    if client_id:
        for medium in ("anime", "manga"):
            s, f = seed_mal(medium, client_id=client_id, data_dir=data_dir, db_path=db_path)
            total["success"] += s
            total["fail"] += f
            logger.info(f"MAL ({medium}): {s} ok, {f} failed")

    s, f = seed_mangaupdates(data_dir=data_dir, db_path=db_path)
    total["success"] += s
    total["fail"] += f
    logger.info(f"MangaUpdates: {s} ok, {f} failed")

    s, f = seed_manami(data_dir=data_dir)
    total["success"] += s
    total["fail"] += f

    logger.info(f"Total: {total['success']} ok, {total['fail']} failed")
    return total
