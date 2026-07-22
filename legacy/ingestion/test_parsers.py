import json
import sys
from pathlib import Path

from legacy.ingestion.seed_entries import SEED_ENTRIES
from ingestion.parsers.parse_anilist import parse as parse_anilist
from ingestion.parsers.parse_mangaupdates import parse as parse_mangaupdates
from ingestion.parsers.parse_manami import parse as parse_manami
from ingestion.parsers.parse_kitsu import parse as parse_kitsu
from ingestion.parsers.parse_mal import parse as parse_mal


DISCOVERY_DIR = Path("data/discovery")
FULL_DIR = Path("data/full")


def _resolve_path(relative: Path) -> Path | None:
    """Check full/ first, then discovery/ fallback."""
    for base in (FULL_DIR, DISCOVERY_DIR):
        candidate = base / relative
        if candidate.exists():
            return candidate
    return None


def load_json(path: Path) -> dict | None:
    if not path.exists():
        return None
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def _source_path(slug: str, medium: str, source: str) -> Path | None:
    return _resolve_path(Path(medium) / source / f"{slug}.json")


def run_parsers(slug: str, medium: str) -> dict[str, dict | str]:
    results: dict[str, dict | str] = {}

    anilist_path = _source_path(slug, medium, "anilist")
    raw = load_json(anilist_path) if anilist_path else None
    if raw:
        try:
            results["anilist"] = parse_anilist(raw)
        except Exception as e:
            results["anilist"] = f"ERROR: {e}"
    else:
        results["anilist"] = "NOT_FOUND"

    if medium == "manga":
        mu_path = _source_path(slug, medium, "mangaupdates")
        raw = load_json(mu_path) if mu_path else None
        if raw:
            try:
                results["mangaupdates"] = parse_mangaupdates(raw)
            except Exception as e:
                results["mangaupdates"] = f"ERROR: {e}"
        else:
            results["mangaupdates"] = "NOT_FOUND"

    kitsu_path = _source_path(slug, medium, "kitsu")
    raw = load_json(kitsu_path) if kitsu_path else None
    if raw:
        try:
            results["kitsu"] = parse_kitsu(raw)
        except Exception as e:
            results["kitsu"] = f"ERROR: {e}"
    else:
        results["kitsu"] = "NOT_FOUND"

    mal_path = _source_path(slug, medium, "mal")
    raw = load_json(mal_path) if mal_path else None
    if raw:
        try:
            results["mal"] = parse_mal(raw)
        except Exception as e:
            results["mal"] = f"ERROR: {e}"
    else:
        results["mal"] = "NOT_FOUND"

    return results


def print_field_matrix(all_results: dict[str, dict[str, dict | str]]):
    fields = [
        "titles", "synopsis", "status", "genres", "tags",
        "score", "popularity", "rank", "demographic",
        "chapters", "volumes", "episodes", "duration", "season", "year",
        "studios", "source_material", "external_ids",
        "staff", "characters", "relations",
        "image_url", "adult", "country", "media_type",
    ]

    for slug_medium, results in sorted(all_results.items()):
        slug, medium = slug_medium.rsplit("_", 1)
        print(f"\n{'='*80}")
        print(f"Entry: {slug} ({medium})")
        print(f"{'='*80}")

        header = f"{'Field':<22}"
        for src in results:
            header += f" | {src:<14}"
        print(header)
        print("-" * len(header))

        for field in fields:
            row = f"{field:<22}"
            has_any = False
            for src, parsed in results.items():
                if isinstance(parsed, dict):
                    val = parsed.get(field)
                    if val is not None and val != [] and val != {} and val != [{}]:
                        display = str(val)[:50].replace("\n", " ")
                        row += f" | {display:<14}"
                        has_any = True
                    else:
                        row += f" | {'—':<14}"
                else:
                    row += f" | {str(parsed)[:14]:<14}"
            if has_any:
                print(row)

        # Print external_ids detail
        print(f"\n  External IDs:")
        for src, parsed_val in results.items():
            if isinstance(parsed_val, dict) and parsed_val.get("external_ids"):
                eids = parsed_val["external_ids"]
                filtered = {k: v for k, v in eids.items() if v}
                if filtered:
                    print(f"    {src}: {filtered}")

        # Print staff detail
        print(f"\n  Staff:")
        for src, parsed_val in results.items():
            if isinstance(parsed_val, dict) and parsed_val.get("staff"):
                staff = parsed_val["staff"]
                for s in staff[:3]:
                    name = s.get("name", "")
                    role = s.get("role", "")
                    if name:
                        print(f"    {src}: {name} ({role})")
                if len(staff) > 3:
                    print(f"    ... +{len(staff) - 3} more")


def main():
    results = {}

    for entry in SEED_ENTRIES:
        slug = entry.slug
        medium = entry.medium
        key = f"{slug}_{medium}"
        parsed = run_parsers(slug, medium)
        results[key] = parsed

    print("\n=== Parser Success/Failure Matrix ===\n")
    sources = ["anilist", "mangaupdates", "kitsu", "mal"]
    header = f"{'Entry':<30}"
    for s in sources:
        header += f" {s:<14}"
    print(header)
    print("-" * (30 + 15 * len(sources)))
    successes = {s: 0 for s in sources}
    for key, parsed in sorted(results.items()):
        row = f"{key:<30}"
        for src in sources:
            val = parsed.get(src)
            if isinstance(val, dict):
                row += f" {'✓':<14}"
                successes[src] += 1
            elif val == "NOT_FOUND":
                row += f" {'—':<14}"
            else:
                row += f" {'✗':<14}"
        print(row)

    print(f"\n{'Totals':<30}")
    for src, count in successes.items():
        print(f"  {src}: {count}/{len(results)}")

    print("\n=== Manami Coverage (anime entries only) ===")
    manami_path = Path("data/full/anime/manami/anime-offline-database.json")
    if manami_path.exists():
        import json
        with open(manami_path) as f:
            raw = json.load(f)
        manami_data = raw.get("data", [])
        mal_ids_in_manami = set()
        for entry in manami_data:
            for url in entry.get("sources", []):
                if "myanimelist.net/anime/" in url:
                    mal_ids_in_manami.add(url.split("/")[-1])
        anime_entries = [e for e in SEED_ENTRIES if e.medium == "anime" and e.mal_id]
        found = sum(1 for e in anime_entries if str(e.mal_id) in mal_ids_in_manami)
        print(f"  Manami coverage: {found}/{len(anime_entries)} anime entries matched by MAL ID")
    else:
        print("  Manami data not found — run `python -m ingestion.dataset_seed manami` first")

    print_field_matrix(results)


if __name__ == "__main__":
    main()
