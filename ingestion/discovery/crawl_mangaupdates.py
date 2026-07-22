"""MangaUpdates independent catalog sweep.

Strategy (from probe results):
  - No unfiltered browse (empty search rejected, 400)
  - /search caps at 10k results per query
  - Genre + type subdivision keeps each slice under the cap
  - 15 req/min rate limit, effective perPage = 25

Iterates every genre + type combination, paginating /series/search and
saving page JSONs to data/discovery/mangaupdates/sweep/{genre}-{type}/

Usage:
    import asyncio
    from ingestion.discovery.crawl_mangaupdates import crawl_mangaupdates_sweep

    asyncio.run(crawl_mangaupdates_sweep())
"""

import asyncio
import json
import logging
import time
from pathlib import Path

import httpx

MU_API = "https://api.mangaupdates.com/v1"

SEARCH_LETTER = "a"
EFFECTIVE_PER_PAGE = 25
MU_RPM = 15

MU_TYPES = ["Manga", "Manhwa", "Manhua", "Novel", "Doujinshi"]

logger = logging.getLogger(__name__)

SWEEP_DIR = Path("data/discovery/mangaupdates/sweep")


def _state_path():
    SWEEP_DIR.mkdir(parents=True, exist_ok=True)
    return SWEEP_DIR / "_state.json"


def _load_state():
    sp = _state_path()
    if sp.exists():
        return json.loads(sp.read_text())
    return {"genre_idx": 0, "type_idx": 0, "page": 1, "finished": False}


def _save_state(s):
    SWEEP_DIR.mkdir(parents=True, exist_ok=True)
    _state_path().write_text(json.dumps(s))


def _page_path(genre: str, mu_type: str, page: int) -> Path:
    sub = SWEEP_DIR / f"{genre}-{mu_type}"
    sub.mkdir(parents=True, exist_ok=True)
    return sub / f"page_{page:05d}.json"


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


async def crawl_mangaupdates_sweep(resume: bool = True) -> dict:
    """Run the full MangaUpdates discovery sweep.

    Returns {"total_saved": N, "genres_processed": N}.
    """
    state = _load_state() if resume else {"genre_idx": 0, "type_idx": 0, "page": 1, "finished": False}

    if state.get("finished"):
        logger.info("Sweep already finished. Delete _state.json to re-run.")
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

    async with httpx.AsyncClient(timeout=30) as client:
        genres = await _fetch_genres(client)

        genre_idx = state["genre_idx"]

        while genre_idx < len(genres):
            genre = genres[genre_idx]
            genre_name = genre["genre"]

            type_idx = state.get("type_idx", 0) if genre_idx == state["genre_idx"] else 0

            while type_idx < len(MU_TYPES):
                mu_type = MU_TYPES[type_idx]

                total_hits = await _fetch_total(client, genre_name, mu_type)
                if total_hits is None:
                    logger.debug("Skipping %s/%s — no results", genre_name, mu_type)
                    break

                # Start page
                page = (state["page"]
                        if (genre_idx == state["genre_idx"] and type_idx == state.get("type_idx", 0))
                        else 1)

                max_pages = (total_hits + EFFECTIVE_PER_PAGE - 1) // EFFECTIVE_PER_PAGE

                while page <= max_pages:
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
                            wait = int(resp.headers.get("Retry-After", 5))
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

                    pp = _page_path(genre_name, mu_type, page)
                    pp.write_text(json.dumps(data, ensure_ascii=False, indent=2))

                    count = len(data["results"])
                    total_saved += count
                    logger.info("%s/%s pg %s/%s: %s entries (total %s)",
                                genre_name, mu_type, page, max_pages, count, total_saved)

                    page += 1
                    state.update({"genre_idx": genre_idx, "type_idx": type_idx, "page": page})
                    _save_state(state)

                type_idx += 1
                state.update({"type_idx": type_idx, "page": 1})

            genre_idx += 1
            state.update({"genre_idx": genre_idx, "type_idx": 0, "page": 1})
            _save_state(state)

    state["finished"] = True
    _save_state(state)
    logger.info("MU sweep complete: %s entries saved from %s genres.",
                total_saved, genre_idx)
    return {"total_saved": total_saved, "genres_processed": genre_idx}