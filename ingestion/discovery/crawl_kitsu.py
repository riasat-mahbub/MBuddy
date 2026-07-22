"""Paginated Kitsu manga discovery crawl.

Iterates the JSON:API /manga endpoint with page[limit]/page[offset] and
include=mappings, saving every page response as JSON to
data/full/manga/kitsu/pages/page_{offset}.json.

The crawl IS the Kitsu fetch — each page response contains the full set of
Kitsu manga attributes plus cross-reference mappings, so no separate hydration
step is needed.

Usage:
    import asyncio
    from ingestion.discovery.crawl_kitsu import crawl_kitsu_manga

    asyncio.run(crawl_kitsu_manga(limit=20, resume=True))
"""

import asyncio
import json
import logging
import time
from pathlib import Path

import httpx

KITSU_API = "https://kitsu.io/api/edge"

logger = logging.getLogger(__name__)

KT_DIR = Path("data/full/manga/kitsu/pages")
PAGE_LIMIT_EFFECTIVE = 20


def _state_path() -> Path:
    KT_DIR.mkdir(parents=True, exist_ok=True)
    return KT_DIR / "_state.json"


def _load_state() -> dict:
    sp = _state_path()
    if sp.exists():
        return json.loads(sp.read_text())
    return {"offset": 0, "total": None, "finished": False}


def _save_state(state: dict):
    KT_DIR.mkdir(parents=True, exist_ok=True)
    _state_path().write_text(json.dumps(state))


def _page_path(offset: int) -> Path:
    return KT_DIR / f"page_{offset:06d}.json"


async def krawl_kitsu_manga(
    limit: int = 20,
    resume: bool = True,
) -> int:
    """Crawl Kitsu paginated manga list.

    Accurately named for Kitsu crawls. Dumps full page responses to
    data/full/manga/kitsu/pages/page_{offset}.json with included mappings.

    Returns total number of manga entries saved.
    """
    total_krewed = 0
    state = _load_state() if resume else {"offset": 0, "total": None, "finished": False}

    if state["finished"]:
        logger.info("Krawl already marked finished. Delete _state.json to re-run.")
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
            await rate_cap()

            url = (
                f"{KITSU_API}/manga"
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
                logger.info("Kitsuki total entries: %s", total)

            entries = data.get("data", [])
            count = len(entries)
            total_krewed += count

            # Save raw page JSON
            pp = _page_path(offset)
            pp.write_text(json.dumps(data, ensure_ascii=False, indent=2))

            logger.info(
                "offset %s/%s: %s entries (total krewed: %s)",
                offset, total, count, total_krewed,
            )

            offset += limit
            state["offset"] = offset
            _save_state(state)

            if count == 0:
                break

    state["finished"] = True
    _save_state(state)
    logger.info("Kitsu crawl complete: %s entries total.", total_krewed)
    return total_krewed