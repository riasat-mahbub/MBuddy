"""Probe the MangaUpdates search API to verify pagination limits, sort
behaviour, and response structure before building the full sweep.

Run standalone:  python -m ingestion.discovery.probe_mangaupdates
"""

import asyncio
import json
import time
from pathlib import Path

import httpx

MU_API = "https://api.mangaupdates.com/v1"


async def probe() -> dict:
    """Run the full suite of probes and return a results dict."""
    findings: dict = {
        "api": MU_API,
        "probed_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "tests": {},
    }

    async with httpx.AsyncClient(timeout=30) as client:
        # ── 1. Genres list ────────────────────────────────────────────
        r = await client.get(f"{MU_API}/genres")
        if r.status_code == 200:
            genres = r.json()
            largest = max(genres, key=lambda g: g["stats"]["series"])
            findings["genres"] = {
                "total": len(genres),
                "largest": {"genre": largest["genre"], "series": largest["stats"]["series"]},
            }
            findings["tests"]["genres_endpoint"] = "ok"
        else:
            findings["tests"]["genres_endpoint"] = f"fail ({r.status_code})"

        # ── 2. Effective perPage ─────────────────────────────────────
        r = await client.post(
            f"{MU_API}/series/search",
            json={"search": "x", "page": 1, "perPage": 100},
        )
        actual_count = len(r.json().get("results", []))
        findings["tests"]["effective_per_page"] = actual_count
        findings["effective_perPage"] = actual_count
        await asyncio.sleep(0.5)

        # ── 3. Exhaustion on broad search (10k cap) ───────────────────
        r = await client.post(
            f"{MU_API}/series/search",
            json={"search": "the", "page": 1, "perPage": 50},
        )
        broad_total = r.json().get("total_hits", 0)
        findings["broad_search_total_hits"] = broad_total
        await asyncio.sleep(0.5)

        r = await client.post(
            f"{MU_API}/series/search",
            json={"search": "the", "page": broad_total // actual_count + 2, "perPage": 50},
        )
        exhausted = r.json()
        findings["pagination_cap"] = {
            "capped_at_total_hits": broad_total,
            "exhausted_at_page": broad_total // actual_count + 1,
            "empty_page_total_hits": exhausted.get("total_hits"),
        }
        findings["tests"]["deep_pagination"] = "ok (no hard cap)" if exhausted.get("total_hits") is not None else "exhausted"

        # ── 4. Unfiltered browse ────────────────────────────────────
        r = await client.post(
            f"{MU_API}/series/search",
            json={"search": "", "page": 1, "perPage": 1},
        })
        findings["tests"]["unfiltered_browse"] = "no (empty search rejected)" if r.status_code == 400 else "yes"

        # ── 5. Genre + type filter ──────────────────────────────────
        r = await client.post(
            f"{MU_API}/series/search",
            json={"search": "a", "page": 1, "perPage": 1, "genre": ["Action"], "type": "Manga"},
        })
        findings["tests"]["genre_type_filter"] = "ok" if r.status_code == 200 else f"fail ({r.status_code})"

        # ── 6. Sort stability ───────────────────────────────────────
        r1 = await client.post(
            f"{MU_API}/series/search",
            json={"search": "x", "page": 1, "perPage": 25},
        )
        await asyncio.sleep(0.3)
        r2 = await client.post(
            f"{MU_API}/series/search",
            json={"search": "x", "page": 1, "perPage": 25},
        )
        ids1 = [r["record"]["series_id"] for r in r1.json()["results"]]
        ids2 = [r["record"]["series_id"] for r in r2.json()["results"]]
        findings["tests"]["sort_stability"] = "stable" if ids1 == ids2 else "unstable"

    return findings


def main():
    data = asyncio.run(probe())
    out_dir = Path("data/discovery/mangaupdates")
    out_dir.mkdir(parents=True, exist_ok=True)
    out_path = out_dir / "probe.json"
    with open(out_path, "w") as f:
        json.dump(data, f, indent=2, ensure_ascii=False, default=str)
    print(json.dumps(data, indent=2, ensure_ascii=False, default=str))
    print(f"\nSaved to {out_path}")


if __name__ == "__main__":
    main()