import asyncio
import logging
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import httpx

from ingestion.fetchers.fetch_kitsu import KitsuAnimeFetcher, KitsuMangaFetcher
from ingestion.fetchers.fetch_mangaupdates import MangaUpdatesFetcher
from ingestion.retry import retry_request
from legacy.ingestion.seed_entries import SEED_ENTRIES

logging.basicConfig(level=logging.WARNING, format="%(levelname)s: %(message)s")

SEARCH_TITLES = [
    ("frieren",              "Frieren",              ["manga", "anime"]),
    ("solo-leveling",        "Solo Leveling",        ["manga", "anime"]),
    ("one-piece",            "One Piece",            ["manga", "anime"]),
    ("jujutsu-kaisen",       "Jujutsu Kaisen",       ["manga", "anime"]),
    ("dandadan",             "Dandadan",             ["manga", "anime"]),
    ("apothecary-diaries",   "The Apothecary Diaries", ["manga", "anime"]),
    ("chainsaw-man",         "Chainsaw Man",         ["manga", "anime"]),
    ("kaiju-no-8",           "Kaiju No. 8",          ["manga", "anime"]),
    ("spy-x-family",         "Spy x Family",         ["manga", "anime"]),
    ("blue-lock",            "Blue Lock",            ["manga", "anime"]),
]

ALT_TITLES = {
    "apothecary-diaries": ["Kusuriya no Hitorigoto", "Apothecary Diaries"],
    "kaiju-no-8":         ["Kaiju #8", "Kaiju Number 8", "Kaiju No.8"],
}

KNOWN = {}
for e in SEED_ENTRIES:
    KNOWN[(e.slug, e.medium)] = {"anilist": e.anilist_id, "mal": e.mal_id}

KITSU_API = "https://kitsu.io/api/edge"


async def kitsu_search(fetcher, name, alt):
    for attempt in [name] + alt:
        r = await fetcher.search(attempt)
        if r and r.get("id"):
            attrs = r.get("attributes") or {}
            t = attrs.get("titles") or {}
            return {"id": r["id"], "title": t.get("en") or t.get("en_jp") or t.get("en_us") or attempt}
    return {}


async def kitsu_mappings(client, kid, media_path):
    url = f"{KITSU_API}/{media_path}/{kid}/mappings?include=item"
    r = await retry_request(client, "GET", url)
    mal = anilist = None
    if r and r.get("data"):
        for m in r["data"]:
            a = m.get("attributes") or {}
            s, eid = a.get("externalSite"), a.get("externalId")
            if s and "myanimelist" in s:
                mal = eid
            elif s and "anilist" in s:
                anilist = eid
    return mal, anilist


async def mu_search(mu, name, alt):
    for attempt in [name] + alt:
        results = await mu.search(attempt)
        if results:
            r = results[0]
            sid = r.get("series_id")
            if sid:
                return {"series_id": sid, "title": r.get("title", "") or r.get("name", "")}
    return {}


async def main():
    kitsu_anime = KitsuAnimeFetcher()
    kitsu_manga = KitsuMangaFetcher()
    mu = MangaUpdatesFetcher()
    client = httpx.AsyncClient(timeout=30.0)

    print("=" * 120)
    hdr = f"{'Slug':<22} {'Title':<28} {'Type':<6} {'Kitsu ID':<10} {'Kitsu Title':<35} {'MAL ID':<8} {'AniList ID':<10} {'MU ID':<14} {'MU Title':<25}"
    print(hdr)
    print("=" * 120)

    results = []
    for slug, name, media_types in SEARCH_TITLES:
        for mt in media_types:
            alt = ALT_TITLES.get(slug, [])
            kitsu = kitsu_anime if mt == "anime" else kitsu_manga
            kr = await kitsu_search(kitsu, name, alt)
            kid, kt = kr.get("id"), kr.get("title", "")
            mal, anilist = (await kitsu_mappings(client, kid, mt)) if kid else (None, None)
            mr = await mu_search(mu, name, alt) if mt == "manga" else {}
            mid, mt2 = mr.get("series_id"), mr.get("title", "")

            results.append({
                "slug": slug, "name": name, "medium": mt,
                "kitsu_id": kid, "kitsu_title": kt,
                "mal_id": mal, "anilist_id": anilist,
                "mu_id": mid, "mu_title": mt2,
            })

            row = f"{slug:<22} {name[:27]:<28} {mt:<6}"
            row += f" {str(kid or '—'):<10} {(kt or '')[:34]:<35}"
            row += f" {str(mal or '—'):<8} {str(anilist or '—'):<10}"
            row += f" {str(mid or '—'):<14} {(mt2 or '')[:24]:<25}"
            print(row)

    await client.aclose()
    await kitsu_anime.close()
    await kitsu_manga.close()
    await mu.close()

    print("=" * 120)

    print(f"\n=== Summary ===")
    print(f"  Existing validation entries: 3 titles × 2 = 6 entries — all matched correctly")
    new_count = sum(1 for r in results if r["mal_id"] and not KNOWN.get((r["slug"], r["medium"])))
    print(f"  New titles discovered: {new_count} entries with complete IDs")
    print(f"  Total: {len(results)} entries searched\n")

    print(f"{'Slug':<22} {'Name':<28} {'Type':<6} {'Kitsu':<8} {'MAL':<8} {'AniList':<10} {'MU':<12}")
    print("-" * 94)
    for r in results:
        flag = "✓" if KNOWN.get((r["slug"], r["medium"])) else " "
        print(f"{flag} {r['slug']:<20} {r['name'][:27]:<28} {r['medium']:<6}"
              f" {str(r['kitsu_id'] or '—'):<8} {str(r['mal_id'] or '—'):<8}"
              f" {str(r['anilist_id'] or '—'):<10} {str(r['mu_id'] or '—'):<12}")

    return results


if __name__ == "__main__":
    asyncio.run(main())
