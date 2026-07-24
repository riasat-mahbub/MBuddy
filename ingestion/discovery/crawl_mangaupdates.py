import logging
import signal

import httpx

from ingestion.database import (
    crawl_page_save,
    crawl_state_load,
    crawl_state_save,
    get_db,
)
from ingestion.retry import RateLimiter, retry_request

logger = logging.getLogger(__name__)

MU_API = "https://api.mangaupdates.com/v1"

_SEARCH_PREFIXES = [chr(c) for c in range(ord("a"), ord("z") + 1)] + [str(d) for d in range(10)]
EFFECTIVE_PER_PAGE = 25
MU_TYPES = ["Manga", "Manhwa", "Manhua", "Novel", "Doujinshi"]
CRAWLER_ID = "mangaupdates_sweep"
_shutdown = False


def _handle_sig(signum, frame):
    global _shutdown
    _shutdown = True


async def _fetch_genres(client: httpx.AsyncClient, rate_limiter: RateLimiter) -> list[dict]:
    await rate_limiter.wait()
    r = await client.get(f"{MU_API}/genres")
    r.raise_for_status()
    return sorted(r.json(), key=lambda g: g["stats"]["series"], reverse=True)


async def _fetch_total(client: httpx.AsyncClient, rate_limiter: RateLimiter, prefix: str, genre: str, mu_type: str) -> int | None:
    await rate_limiter.wait()
    body = {"search": prefix, "page": 1, "perPage": 1, "genre": [genre], "type": mu_type}
    r = await client.post(f"{MU_API}/series/search", json=body)
    if r.status_code != 200:
        return None
    return r.json().get("total_hits")


async def crawl_mangaupdates_sweep(resume: bool = True, db_path: str | None = None, progress=None, genre_progress=None, force: bool = False) -> dict:
    global _shutdown
    _shutdown = False
    signal.signal(signal.SIGINT, _handle_sig)
    signal.signal(signal.SIGTERM, _handle_sig)

    db = get_db(db_path)
    rate_limiter = RateLimiter(15)

    default_state = {"prefix_idx": 0, "genre_idx": 0, "type_idx": 0, "page": 1, "page_num": 0, "finished": False}

    if resume:
        saved_state = crawl_state_load(db, CRAWLER_ID)
        state = saved_state or dict(default_state)
        if saved_state:
            # Migration: old finished state without prefix_idx — reset completely
            if state.get("finished") and "prefix_idx" not in state:
                logger.warning("Old sweep state without prefix support detected — resetting.")
                state = dict(default_state)
            elif "prefix_idx" not in state:
                state["prefix_idx"] = 0
            logger.info("Resumed from prefix_idx=%s genre_idx=%s type_idx=%s page=%s page_num=%s",
                        state.get("prefix_idx"), state.get("genre_idx"), state.get("type_idx"),
                        state.get("page"), state.get("page_num", 0))
    else:
        state = dict(default_state)

    if state.get("finished") and not force:
        logger.info("Sweep already finished. Clear crawl_state to re-run or use force=True.")
        return {"total_saved": 0, "genres_processed": 0}

    if force and state.get("finished"):
        logger.info("Force mode: ignoring finished state, starting fresh sweep.")
        state = dict(default_state)

    total_saved = 0
    page_num = state.get("page_num", 0)
    saved_prefix_idx = state["prefix_idx"]
    saved_genre_idx = state["genre_idx"]
    saved_type_idx = state.get("type_idx", 0)

    try:
        async with httpx.AsyncClient(timeout=30) as client:
            genres = await _fetch_genres(client, rate_limiter)
            if genre_progress:
                genre_progress.reset(total=len(genres))

            prefix_idx = saved_prefix_idx

            while prefix_idx < len(_SEARCH_PREFIXES):
                if _shutdown:
                    crawl_state_save(db, CRAWLER_ID, state)
                    break

                prefix = _SEARCH_PREFIXES[prefix_idx]
                logger.info("Processing prefix='%s' (%s/%s)", prefix, prefix_idx + 1, len(_SEARCH_PREFIXES))

                genre_idx = saved_genre_idx if prefix_idx == saved_prefix_idx else 0

                while genre_idx < len(genres):
                    if _shutdown:
                        crawl_state_save(db, CRAWLER_ID, state)
                        break

                    genre = genres[genre_idx]
                    genre_name = genre["genre"]

                    type_idx = (
                        saved_type_idx
                        if (prefix_idx == saved_prefix_idx and genre_idx == saved_genre_idx)
                        else 0
                    )
                    genre_total_hits = 0

                    while type_idx < len(MU_TYPES):
                        if _shutdown:
                            break

                        mu_type = MU_TYPES[type_idx]

                        total_hits = await _fetch_total(client, rate_limiter, prefix, genre_name, mu_type)
                        if total_hits is None:
                            logger.debug("Skipping %s/%s/%s — API error", prefix, genre_name, mu_type)
                            type_idx += 1
                            state.update({"type_idx": type_idx, "page": 1})
                            continue
                        if total_hits == 0:
                            logger.debug("Skipping %s/%s/%s — no results", prefix, genre_name, mu_type)
                            type_idx += 1
                            state.update({"type_idx": type_idx, "page": 1})
                            continue

                        genre_total_hits += total_hits

                        page = (
                            state["page"]
                            if (prefix_idx == saved_prefix_idx and genre_idx == saved_genre_idx and type_idx == saved_type_idx)
                            else 1
                        )

                        max_pages = (total_hits + EFFECTIVE_PER_PAGE - 1) // EFFECTIVE_PER_PAGE

                        while page <= max_pages:
                            if _shutdown:
                                break

                            body = {
                                "search": prefix,
                                "page": page,
                                "perPage": 50,
                                "genre": [genre_name],
                                "type": mu_type,
                            }

                            data = await retry_request(
                                client, "POST", f"{MU_API}/series/search",
                                rate_limiter=rate_limiter,
                                json=body,
                            )
                            if data is None:
                                logger.error("Retries exhausted for %s/%s/%s pg %s", prefix, genre_name, mu_type, page)
                                break

                            if not data.get("results"):
                                break

                            crawl_page_save(db, "mangaupdates", "manga", page_num, data)

                            count = len(data["results"])
                            total_saved += count
                            logger.info("%s/%s/%s pg %s/%s: %s entries (total %s)",
                                        prefix, genre_name, mu_type, page, max_pages, count, total_saved)

                            if progress is not None:
                                progress.update(count)

                            page += 1
                            page_num += 1
                            state.update({"prefix_idx": prefix_idx, "genre_idx": genre_idx,
                                         "type_idx": type_idx, "page": page, "page_num": page_num})
                            crawl_state_save(db, CRAWLER_ID, state)

                        type_idx += 1
                        state.update({"type_idx": type_idx, "page": 1})

                        if _shutdown:
                            break

                    if genre_progress:
                        genre_progress.update(1)

                    if _shutdown:
                        break

                    genre_idx += 1
                    state.update({"prefix_idx": prefix_idx, "genre_idx": genre_idx, "type_idx": 0, "page": 1})
                    crawl_state_save(db, CRAWLER_ID, state)

                if _shutdown:
                    break

                prefix_idx += 1
                state.update({"prefix_idx": prefix_idx, "genre_idx": 0, "type_idx": 0, "page": 1})
                crawl_state_save(db, CRAWLER_ID, state)

        state["finished"] = True
        crawl_state_save(db, CRAWLER_ID, state)
        logger.info("MU sweep complete: %s entries saved.", total_saved)
    finally:
        db.close()

    return {"total_saved": total_saved, "genres_processed": genre_idx if 'genre_idx' in locals() else 0}
