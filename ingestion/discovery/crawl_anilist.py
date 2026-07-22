import asyncio
import logging
import signal
import time

import httpx

from ingestion.database import (
    DB_PATH as DEFAULT_DB_PATH,
    crawl_page_save,
    crawl_state_load,
    crawl_state_save,
    get_db,
)

ANILIST_API = "https://graphql.anilist.co"

MANGA_DISCOVERY_QUERY = """
query ($page: Int, $perPage: Int) {
  Page(page: $page, perPage: $perPage) {
    pageInfo {
      total currentPage lastPage hasNextPage perPage
    }
    media(type: MANGA, sort: ID) {
      id
      idMal
      title { romaji english native }
      synonyms
      description
      type
      format
      status
      chapters
      volumes
      genres
      tags { name rank isMediaSpoiler }
      averageScore
      meanScore
      popularity
      favourites
      coverImage { large color }
      bannerImage
      staff { edges { role node { id name { full } image { large } } } }
      characters { edges { role node { id name { full } image { large } description } } }
      relations { edges { relationType node { id title { romaji } type format } } }
      recommendations { edges { node { mediaRecommendation { id title { romaji } } rating } } }
      externalLinks { site url id }
      isAdult
      countryOfOrigin
      updatedAt
    }
  }
}
"""

logger = logging.getLogger(__name__)
CRAWLER_ID = "anilist_manga"
PAGE_SIZE_EFFECT = 50
_shutdown = False


def _handle_sig(signum, frame):
    global _shutdown
    _shutdown = True


async def crawl_anilist_manga(
    page_size: int = 50,
    resume: bool = True,
    db_path: str | None = None,
) -> int:
    global _shutdown
    _shutdown = False
    signal.signal(signal.SIGINT, _handle_sig)
    signal.signal(signal.SIGTERM, _handle_sig)

    db = get_db(db_path or DEFAULT_DB_PATH)
    total_saved = 0

    try:
        if resume:
            saved_state = crawl_state_load(db, CRAWLER_ID)
            state = saved_state or {"page": 0, "finished": False}
            if saved_state:
                logger.info("Resumed from page %s", state.get("page", 0))
        else:
            state = {"page": 0, "finished": False}

        if state.get("finished"):
            logger.info("Crawl already marked finished. Clear crawl_state to re-run.")
            return 0

        start_page = state.get("page", 0) + 1
        request_times: list[float] = []
        rate_lock = asyncio.Lock()

        async def rate_limit():
            async with rate_lock:
                now = time.monotonic()
                while request_times and request_times[0] < now - 60:
                    request_times.pop(0)
                if len(request_times) >= 90:
                    wait = request_times[0] + 60 - now
                    if wait > 0:
                        await asyncio.sleep(wait)
                request_times.append(time.monotonic())

        async with httpx.AsyncClient(timeout=30) as client:
            page = start_page

            while True:
                if _shutdown:
                    logger.info("Shutdown requested, saving state at page %s", page)
                    crawl_state_save(db, CRAWLER_ID, {"page": page - 1, "finished": False})
                    break

                await rate_limit()

                size = min(page_size, PAGE_SIZE_EFFECT)
                payload = {
                    "query": MANGA_DISCOVERY_QUERY,
                    "variables": {"page": page, "perPage": size},
                }

                for attempt in range(5):
                    resp = await client.post(ANILIST_API, json=payload)
                    if resp.status_code == 429:
                        wait = int(resp.headers.get("Retry-After", "5"))
                        logger.warning("429 [page %s] — sleeping %ss", page, wait)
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
                    logger.error("Page %s exhausted retries", page)
                    break

                resp.raise_for_status()
                data = resp.json()

                page_info = data.get("data", {}).get("Page", {}).get("pageInfo", {})
                media = data.get("data", {}).get("Page", {}).get("media") or []

                crawl_page_save(db, "anilist", "manga", page, data)

                count = len(media)
                total_saved += count
                has_next = page_info.get("hasNextPage")
                logger.info(
                    "page %s: %s entries (total %s) [hasNext=%s]",
                    page, count, total_saved, has_next,
                )

                state["page"] = page
                crawl_state_save(db, CRAWLER_ID, state)

                if not has_next:
                    state["finished"] = True
                    crawl_state_save(db, CRAWLER_ID, state)
                    logger.info("AniList crawl complete: %s pages, %s entries.", page, total_saved)
                    break

                page += 1
    finally:
        db.close()

    return total_saved