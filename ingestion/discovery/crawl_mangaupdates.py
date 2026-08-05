"""MangaUpdates exhaustive crawl via recursive letter-prefix enumeration.

The MU API's ``/v1/series/search`` endpoint has a hard 10,000-result cap
per query.  The ``letter`` request parameter acts as an alphabetical seek
position into MU's title index.  We subdivide the catalog: probe a prefix,
and if the result count hits the cap, recurse deeper (append a-z) until
every branch stays under 10k.

Key API constraints discovered empirically:
- ``letter`` with pure-letter multi-character values (aa..zz) works correctly
- ``letter`` with any digit in a multi-character value (a0, 0a, 00) is silently
  ignored by the API (returns top of index)
- ``letter`` values longer than 3 characters always return HTTP 400
"""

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

# Single-character prefixes for recursive subdivision.
_CHARS = "abcdefghijklmnopqrstuvwxyz"
_DIGITS = "0123456789"
_MAX_LETTER_DEPTH = 3
EFFECTIVE_PER_PAGE = 50
CRAWLER_ID = "mangaupdates_sweep"
_shutdown = False


def _handle_sig(signum, frame):
    global _shutdown
    _shutdown = True


async def _probe(
    client: httpx.AsyncClient,
    rate_limiter: RateLimiter,
    prefix: str,
) -> int:
    """Return ``total_hits`` for *prefix*, or -1 on error."""
    body = {"letter": prefix, "perpage": 1, "page": 1, "stype": "title"}
    data = await retry_request(
        client, "POST", f"{MU_API}/series/search",
        rate_limiter=rate_limiter, json=body,
    )
    if data is None:
        return -1
    return data.get("total_hits", 0)


async def _discover_prefixes(
    client: httpx.AsyncClient,
    rate_limiter: RateLimiter,
    state: dict,
    db,
) -> list[tuple[str, int]]:
    leaves: list[tuple[str, int]] = list(state.get("leaves", []))
    stack: list[str] = list(state.get("stack", []))

    if not stack and not leaves:
        stack = [c for c in reversed(_CHARS + _DIGITS)]

    while stack:
        if _shutdown:
            break

        prefix = stack.pop()
        depth = len(prefix)

        if depth > _MAX_LETTER_DEPTH:
            continue

        hits = await _probe(client, rate_limiter, prefix)

        if hits <= 0:
            continue

        has_digit = any(c in _DIGITS for c in prefix)
        if has_digit and depth > 1:
            if hits > 0:
                leaves.append((prefix, hits))
                logger.info("digit prefix %s (%d) — leaf", prefix, hits)
            continue

        if hits >= 10000:
            if depth >= _MAX_LETTER_DEPTH:
                leaves.append((prefix, hits))
                logger.info("depth-capped %s (%d) — leaf", prefix, hits)
            else:
                for c in reversed(_CHARS):
                    stack.append(prefix + c)
                logger.info(
                    "subdividing %s (%d) — depth=%d, stack=%d",
                    prefix, hits, depth, len(stack),
                )
        else:
            leaves.append((prefix, hits))

        state["leaves"] = leaves
        state["stack"] = stack
        crawl_state_save(db, CRAWLER_ID, state)

    leaves.sort(key=lambda x: x[0])
    return leaves


async def _crawl_leaf(
    client: httpx.AsyncClient,
    rate_limiter: RateLimiter,
    db,
    prefix: str,
    total_hits: int,
    seen_ids: set[int],
    progress,
    page_num: int,
    start_page: int = 1,
) -> tuple[int, int]:
    """Paginate one leaf prefix, deduplicate, save to DB.

    Returns ``(saved, new_page_num)``.
    """
    saved = 0
    page = start_page
    max_pages = (total_hits + EFFECTIVE_PER_PAGE - 1) // EFFECTIVE_PER_PAGE

    while page <= max_pages:
        if _shutdown:
            break

        body = {
            "letter": prefix,
            "perpage": EFFECTIVE_PER_PAGE,
            "page": page,
            "stype": "title",
            "orderby": "title",
        }
        data = await retry_request(
            client, "POST", f"{MU_API}/series/search",
            rate_limiter=rate_limiter, json=body,
        )
        if data is None:
            break

        results = data.get("results", [])
        if not results:
            break

        # Deduplicate
        new_records = [
            r for r in results
            if r["record"]["series_id"] not in seen_ids
        ]
        for r in new_records:
            seen_ids.add(r["record"]["series_id"])

        if new_records:
            crawl_page_save(db, "mangaupdates", "manga", page_num, {"results": new_records})
            saved += len(new_records)

        if progress is not None:
            progress.update(len(new_records))

        page += 1
        page_num += 1

    logger.info(
        "leaf %s: %s saved (page %s–%s of %s)",
        prefix, saved, start_page, page - 1, max_pages,
    )
    return saved, page_num


async def crawl_mangaupdates_sweep(
    resume: bool = True,
    db_path: str | None = None,
    progress=None,
    genre_progress=None,  # kept for backward compatibility, unused
    force: bool = False,
) -> dict:
    """Exhaustive MU catalog crawl via recursive letter-prefix enumeration.

    Parameters
    ----------
    resume : bool
        If true, pick up from the last saved checkpoint.  If false,
        start a fresh crawl from scratch (deletes old state).
    db_path : str or None
        Path to the SQLite database.  ``None`` uses :func:`get_db` default.
    progress : tqdm or None
        Progress bar for per-entry counts.
    genre_progress : tqdm or None
        Kept for backward compatibility; no longer used.
    force : bool
        If true, re-crawl even if the previous run finished.

    Returns
    -------
    dict
        ``{"total_saved": int}``
    """
    global _shutdown
    _shutdown = False
    signal.signal(signal.SIGINT, _handle_sig)
    signal.signal(signal.SIGTERM, _handle_sig)

    db = get_db(db_path)
    rate_limiter = RateLimiter(15)

    # Default state for a brand-new crawl
    default_state = {
        "phase": "discover",
        "stack": [],
        "leaves": [],
        "leaf_idx": 0,
        "leaf_page": 1,
        "page_num": 0,
        "total_unique": 0,
        "finished": False,
    }

    # ── Load or initialise state ──────────────────────────────
    if resume:
        saved_state = crawl_state_load(db, CRAWLER_ID)
        if saved_state and "phase" not in saved_state:
            # Migration: old (broken) state — start from scratch
            logger.warning("Old-style MU state detected — starting fresh.")
            state = dict(default_state)
        elif saved_state:
            state = saved_state
            # Detect corrupt state: marked finished but never crawled anything
            if (state.get("finished")
                    and state.get("total_unique", 0) == 0
                    and state.get("leaf_idx", 0) == 0
                    and state.get("phase") == "crawl"
                    and state.get("leaves")):
                logger.warning(
                    "Corrupt finished state detected — resetting to discovery."
                )
                state = dict(default_state)
            logger.info(
                "Resumed state: phase=%s leaf_idx=%s total_unique=%s",
                state.get("phase"), state.get("leaf_idx"), state.get("total_unique"),
            )
        else:
            state = dict(default_state)
    else:
        state = dict(default_state)

    if state.get("finished") and not force:
        logger.info("MU sweep already finished.  Set force=True or clear crawl_state to re-run.")
        db.close()
        return {"total_saved": state.get("total_unique", 0)}

    if force:
        state = dict(default_state)
        logger.info("Force mode — starting fresh.")

    try:
        async with httpx.AsyncClient(timeout=30) as client:

            # ── Phase 1: Discover all crawlable leaf prefixes ──
            if state["phase"] == "discover":
                leaves = await _discover_prefixes(client, rate_limiter, state, db)
                state["phase"] = "crawl"
                state["leaves"] = leaves
                state["leaf_idx"] = 0
                state["leaf_page"] = 1
                # Remove temporary discovery state
                state.pop("stack", None)
                crawl_state_save(db, CRAWLER_ID, state)
                logger.info(
                    "Discovery complete — %d leaf prefixes, ~%d expected entries",
                    len(leaves), sum(h for _, h in leaves),
                )

            # ── Phase 2: Crawl each leaf prefix ────────────────
            leaves = state["leaves"]
            if not leaves:
                logger.warning("No leaf prefixes to crawl — is the catalog empty?")
                state["finished"] = True
                crawl_state_save(db, CRAWLER_ID, state)
                return {"total_saved": 0}

            # Rebuild seen_ids from already-saved crawl data for correct dedup
            seen_ids: set[int] = set()
            for row in db.execute(
                "SELECT data_json FROM crawl_pages WHERE source='mangaupdates' AND medium='manga'"
            ).fetchall():
                try:
                    for r in row["data_json"].get("results", []):
                        sid = r.get("record", {}).get("series_id")
                        if sid:
                            seen_ids.add(sid)
                except (TypeError, AttributeError):
                    pass
            logger.info("Loaded %d existing IDs from DB for dedup", len(seen_ids))

            page_num = state.get("page_num", 0)
            total_unique = state.get("total_unique", 0)

            for i in range(state["leaf_idx"], len(leaves)):
                if _shutdown:
                    break

                prefix, hits = leaves[i]
                start_page = state["leaf_page"] if i == state["leaf_idx"] else 1

                saved, page_num = await _crawl_leaf(
                    client, rate_limiter, db,
                    prefix, hits, seen_ids,
                    progress, page_num, start_page,
                )
                total_unique += saved

                state.update({
                    "leaf_idx": i + 1,
                    "leaf_page": 1,
                    "page_num": page_num,
                    "total_unique": total_unique,
                })
                crawl_state_save(db, CRAWLER_ID, state)

                if progress is not None and hasattr(progress, "set_description"):
                    if saved > 0:
                        progress.set_description(
                            f"MU ({prefix}, +{saved}, ∼{total_unique})"
                        )

            if not _shutdown:
                state["finished"] = True
                crawl_state_save(db, CRAWLER_ID, state)
                logger.info("MU sweep complete: %s unique entries saved", total_unique)
            else:
                logger.info(
                    "MU sweep interrupted — %s unique entries saved so far "
                    "(resume on next run)", total_unique
                )

    finally:
        db.close()

    return {"total_saved": total_unique}
