"""Paginated AniList manga discovery crawl.

Iterates the GraphQL Page endpoint (sort: ID) saving every full page
response as JSON to data/full/manga/anilist/pages/page_N.json.

The crawl IS the AniList fetch — every entry in each page response contains
the full MANGA_QUERY field set, so no separate hydration step is needed.

Usage:
    import asyncio
    from ingestion.discovery.crawl_anilist import crawl_anilist_manga

    asyncio.run(crawl_anilist_manga(page_size=50, resume=True))
"""

import asyncio
import json
import logging
import time
from pathlib import Path

import httpx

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

AL_DIR = Path("data/full/manga/anilist/pages")
PAGE_SIZE_EFFECTIVE = 50   # max AniList allows per page


def _state_path() -> Path:
    AL_DIR.mkdir(parents=True, exist_ok=True)
    return AL_DIR / "_state.json"


def _load_state() -> dict:
    sp = _state_path()
    if sp.exists():
        return json.loads(sp.read_text())
    return {"page": 0, "finished": False}


def _save_state(state: dict):
    AL_DIR.mkdir(parents=True, exist_ok=True)
    _state_path().write_text(json.dumps(state))


def _page_path(page: int) -> Path:
    return AL_DIR / f"page_{page:05d}.json"


async def crawl_anilist_manga(
    page_size: int = 50,
    resume: bool = True,
) -> int:
    """Crawl AniList paginated manga list.

    Returns total number of media entries saved.
    Uses a sliding-window rate limiter at 90 req/min.
    Checkpoints after every successful page.
    """
    total_saved = 0
    state = _load_state() if resume else {"page": 0, "finished": False}

    if state["finished"]:
        logger.info("Crawl already marked finished. Delete _state.json to re-run.")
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
            await rate_limit()

            size = min(page_size, PAGE_SIZE_EFFECTIVE)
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

            # Save raw page JSON
            pp = _page_path(page)
            pp.write_text(json.dumps(data, ensure_ascii=False, indent=2))

            count = len(media)
            total_saved += count
            has_next = page_info.get("hasNextPage")
            logger.info(
                "page %s: %s entries (total %s) [hasNext=%s]",
                page, count, total_saved, has_next,
            )

            state["page"] = page
            _save_state(state)

            if not has_next:
                state["finished"] = True
                _save_state(state)
                logger.info("AniList crawl complete: %s pages, %s entries.", page, total_saved)
                break

            page += 1

    return total_saved