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

KITSU_API = "https://kitsu.io/api/edge"

logger = logging.getLogger(__name__)
CRAWLER_ID = "kitsu_manga"
PAGE_LIMIT_EFFECTIVE = 20
_shutdown = False


def _handle_sig(signum, frame):
    global _shutdown
    _shutdown = True


async def crawl_kitsu_manga(
    limit: int = 20,
    resume: bool = True,
    db_path: str | None = None,
) -> int:
    global _shutdown
    _shutdown = False
    signal.signal(signal.SIGINT, _handle_sig)
    signal.signal(signal.SIGTERM, _handle_sig)

    db = get_db(db_path)
    total_krewed = 0

    try:
        if resume:
            saved_state = crawl_state_load(db, CRAWLER_ID)
            state = saved_state or {"offset": 0, "total": None, "finished": False}
            if saved_state:
                logger.info("Resumed from offset %s", state.get("offset", 0))
        else:
            state = {"offset": 0, "total": None, "finished": False}

        if state.get("finished"):
            logger.info("Krawl already marked finished. Clear crawl_state to re-run.")
            return 0

        offset = state.get("offset", 0)
        total = state.get("total")

        request_times: list[float] = []
        rate_lock = asyncio.Lock()

        async def rate_cap():
            async with rate_lock:
                now = time.monotonic()
                while request_times and request_times[0] < now - 60:
                    request_times.pop(0)
                if len(request_times) >= 60:
                    wait = request_times[0] + 60 - now
                    if wait > 0:
                        await asyncio.sleep(wait)
                request_times.append(time.monotonic())

        async with httpx.AsyncClient(timeout=30) as client:
            while total is None or offset < total:
                if _shutdown:
                    logger.info("Shutdown requested, saving state at offset %s", offset)
                    crawl_state_save(db, CRAWLER_ID, {"offset": offset, "total": total, "finished": False})
                    break

                await rate_cap()

                url = (
                    f"{KITK_API}/manga"
                    f"?page[limit]={limit}&page[offset]={offset}"
                    "&include=mappings"
                    "&fields[mappings]=externalSite,externalId"
                )

                for attempt in range(5):
                    resp = await client.get(url)
                    if resp.status_code == 429:
                        wait = int(resp.headers.get("Retry-After", 5))
                        logger.warning("429 [offset %s] — sleeping %ss", offset, wait)
                        await asyncio.sleep(wait)
                        continue
                    if resp.status_code in (502, 503, 504):
                        wait = 10 * (attempt + 1)
                        logger.warning("HTTP %s — sleeping %ds [attempt %d]",
                                       resp.status_code, wait, attempt + 1)
                        await asyncio.sleep(wait)
                        continue
                    break
                else:
                    logger.error("Offset %s exhausted retries", offset)
                    break

                resp.raise_for_status()
                data = resp.json()

                if total is None:
                    total = data.get("meta", {}).get("count", 0)
                    state["total"] = total
                    logger.info("Kitsu total entries: %s", total)

                entries = data.get("data", [])
                count = len(entries)
                total_krewed += count

                crawl_page_save(db, "kitsu", "manga", offset, data)

                logger.info(
                    "offset %s/%s: %s entries (total krewed: %s)",
                    offset, total, count, total_krewed,
                )

                offset += limit
                state["offset"] = offset
                crawl_state_save(db, CRAWLER_ID, state)

                if count == 0:
                    break

        state["finished"] = True
        crawl_state_save(db, CRAWLER_ID, state)
        logger.info("Kitsu crawl complete: %s entries total.", total_krewed)
    finally:
        db.close()

    return total_krewed