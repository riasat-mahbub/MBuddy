import asyncio
import logging
import signal
import time

import httpx

from ingestion.database import (
    crawl_page_save,
    crawl_state_load,
    crawl_state_save,
    get_db,
)

MU_API = "https://api.mangaupdates.com/v1"

SEARCH_LETTER = "a"
EFFECTIVE_PER_PAGE = 25
MU_RPM = 15

MU_TYPES = ["Manga", "Manhwa", "Manhua", "Novel", "Doujinshi"]
CRAWLER_ID = "mangaupdates_sweep"

logger = logging.getLogger(__name__)
_shutdown = False


def _handle_sig(signum, frame):
    global _shutdown
    _shutdown = True


async def _fetch_genres(client: httpx.AsyncClient) -> list[dict]:
    r = await client.get(f"{MU_API}/genres")
    r.raise_for_status()
    return sorted(r.json(), key=lambda g: g["stats"]["series"], reverse=True)


async def _fetch_total(client: httpx.AsyncClient, genre: str, mu_type: str) -> int | None:
    body = {"search": SEARCH_LETTER, "page": 1, "perPage": 1, "genre": [genre], "type": mu_type}
    r = await client.post(f"{MU_API}/series/search", json=body)
    if r.status_code != 200:
        return None
    return r.json().get("total_hits")


async def crawl_mangaupdates_sweep(resume: bool = True, db_path: str | None = None) -> dict:
    global _shutdown
    _shutdown = False
    signal.signal(signal.SIGINT, _handle_sig)
    signal.signal(signal.SIGTERM, _handle_sig)

    db = get_db(db_path)

    if resume:
        saved_state = crawl_state_load(db, CRAWLER_ID)
        state = saved_state or {"genre_idx": 0, "type_idx": 0, "page": 1, "finished": False}
        if saved_state:
            logger.info("Resumed from genre_idx=%s type_idx=%s page=%s",
                        state.get("genre_idx"), state.get("type_idx"), state.get("page"))
    else:
        state = {"genre_idx": 0, "type_idx": 0, "page": 1, "finished": False}

    if state.get("finished"):
        logger.info("Sweep already finished. Clear crawl_state to re-run.")
        return {"total_saved": 0, "genres_processed": 0}

    request_times: list[float] = []
    rate_lock = asyncio.Lock()

    async def rate_cap():
        async with rate_lock:
            now = time.monotonic()
            while request_times and request_times[0] < now - 60:
                request_times.pop(0)
            if len(request_times) >= MU_RPM:
                wait = request_times[0] + 60 - now
                if wait > 0:
                    await asyncio.sleep(wait)
            request_times.append(time.monotonic())

    total_saved = 0

    try:
        async with httpx.AsyncClient(timeout=30) as client:
            genres = await _fetch_genres(client)

            genre_idx = state["genre_idx"]

            while genre_idx < len(genres):
                if _shutdown:
                    crawl_state_save(db, CRAWLER_ID, state)
                    break

                genre = genres[genre_idx]
                genre_name = genre["genre"]

                type_idx = state.get("type_idx", 0) if genre_idx == state["genre_idx"] else 0

                while type_idx < len(MU_TYPES):
                    if _shutdown:
                        break

                    mu_type = MU_TYPES[type_idx]

                    total_hits = await _fetch_total(client, genre_name, mu_type)
                    if total_hits is None:
                        logger.debug("Skipping %s/%s — no results", genre_name, mu_type)
                        break

                    page = (state["page"]
                            if (genre_idx == state["genre_idx"] and type_idx == state.get("type_idx", 0))
                            else 1)

                    max_pages = (total_hits + EFFECTIVE_PER_PAGE - 1) // EFFECTIVE_PER_PAGE

                    while page <= max_pages:
                        if _shutdown:
                            break

                        await rate_cap()

                        body = {
                            "search": SEARCH_LETTER,
                            "page": page,
                            "perPage": 50,
                            "genre": [genre_name],
                            "type": mu_type,
                        }

                        for attempt in range(5):
                            resp = await client.post(f"{MU_API}/series/search", json=body)
                            if resp.status_code == 429:
                                wait = int(resp.headers.get("Retry-After", "5"))
                                logger.warning("429 — sleeping %ss", wait)
                                await asyncio.sleep(wait)
                                continue
                            if resp.status_code in (502, 503, 504):
                                wait = 10 * (attempt + 1)
                                await asyncio.sleep(wait)
                                continue
                            break
                        else:
                            logger.error("Retries exhausted for %s/%s pg %s", genre_name, mu_type, page)
                            break

                        resp.raise_for_status()
                        data = resp.json()

                        if not data.get("results"):
                            break

                        crawl_page_save(db, "mangaupdates", "manga", page, data)

                        count = len(data["results"])
                        total_saved += count
                        logger.info("%s/%s pg %s/%s: %s entries (total %s)",
                                    genre_name, mu_type, page, max_pages, count, total_saved)

                        page += 1
                        state.update({"genre_idx": genre_idx, "type_idx": type_idx, "page": page})
                        crawl_state_save(db, CRAWLER_ID, state)

                    type_idx += 1
                    state.update({"type_idx": type_idx, "page": 1})

                    if _shutdown:
                        break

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