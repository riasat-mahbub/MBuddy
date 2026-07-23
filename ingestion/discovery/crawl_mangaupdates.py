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

SEARCH_LETTER = "a"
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


async def _fetch_total(client: httpx.AsyncClient, rate_limiter: RateLimiter, genre: str, mu_type: str) -> int | None:
    await rate_limiter.wait()
    body = {"search": SEARCH_LETTER, "page": 1, "perPage": 1, "genre": [genre], "type": mu_type}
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

    if resume:
        saved_state = crawl_state_load(db, CRAWLER_ID)
        state = saved_state or {"genre_idx": 0, "type_idx": 0, "page": 1, "page_num": 0, "finished": False}
        if saved_state:
            logger.info("Resumed from genre_idx=%s type_idx=%s page=%s page_num=%s",
                        state.get("genre_idx"), state.get("type_idx"), state.get("page"), state.get("page_num", 0))
    else:
        state = {"genre_idx": 0, "type_idx": 0, "page": 1, "page_num": 0, "finished": False}

    if state.get("finished") and not force:
        logger.info("Sweep already finished. Clear crawl_state to re-run or use force=True.")
        return {"total_saved": 0, "genres_processed": 0}

    if force and state.get("finished"):
        logger.info("Force mode: ignoring finished state, starting fresh sweep.")
        state = {"genre_idx": 0, "type_idx": 0, "page": 1, "page_num": 0, "finished": False}

    total_saved = 0
    page_num = state.get("page_num", 0)

    try:
        async with httpx.AsyncClient(timeout=30) as client:
            genres = await _fetch_genres(client, rate_limiter)
            if genre_progress:
                genre_progress.reset(total=len(genres))

            genre_idx = state["genre_idx"]

            while genre_idx < len(genres):
                if _shutdown:
                    crawl_state_save(db, CRAWLER_ID, state)
                    break

                genre = genres[genre_idx]
                genre_name = genre["genre"]

                type_idx = state.get("type_idx", 0) if genre_idx == state["genre_idx"] else 0
                genre_total_hits = 0

                while type_idx < len(MU_TYPES):
                    if _shutdown:
                        break

                    mu_type = MU_TYPES[type_idx]

                    total_hits = await _fetch_total(client, rate_limiter, genre_name, mu_type)
                    if total_hits is None:
                        logger.debug("Skipping %s/%s — no results", genre_name, mu_type)
                        break

                    genre_total_hits += total_hits

                    page = (state["page"]
                            if (genre_idx == state["genre_idx"] and type_idx == state.get("type_idx", 0))
                            else 1)

                    max_pages = (total_hits + EFFECTIVE_PER_PAGE - 1) // EFFECTIVE_PER_PAGE

                    while page <= max_pages:
                        if _shutdown:
                            break

                        body = {
                            "search": SEARCH_LETTER,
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
                            logger.error("Retries exhausted for %s/%s pg %s", genre_name, mu_type, page)
                            break

                        if not data.get("results"):
                            break

                        crawl_page_save(db, "mangaupdates", "manga", page_num, data)

                        count = len(data["results"])
                        total_saved += count
                        logger.info("%s/%s pg %s/%s: %s entries (total %s)",
                                    genre_name, mu_type, page, max_pages, count, total_saved)

                        if progress is not None:
                            progress.update(count)

                        page += 1
                        page_num += 1
                        state.update({"genre_idx": genre_idx, "type_idx": type_idx, "page": page, "page_num": page_num})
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
                state.update({"genre_idx": genre_idx, "type_idx": 0, "page": 1})
                crawl_state_save(db, CRAWLER_ID, state)

        state["finished"] = True
        crawl_state_save(db, CRAWLER_ID, state)
        logger.info("MU sweep complete: %s entries saved from %s genres.",
                    total_saved, genre_idx)
    finally:
        db.close()

    return {"total_saved": total_saved, "genres_processed": genre_idx}
