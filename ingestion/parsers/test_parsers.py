import json
import sys
from pathlib import Path

from ingestion.seed_entries import SEED_ENTRIES
from ingestion.parsers.parse_anilist import parse as parse_anilist
from ingestion.parsers.parse_jikan import parse as parse_jikan
from ingestion.parsers.parse_mangaupdates import parse as parse_mangaupdates
from ingestion.parsers.parse_manami import parse as parse_manami


DISCOVERY_DIR = Path("data/discovery")


def load_json(path: Path) -> dict | None:
    if not path.exists():
        return None
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def run_parsers(slug: str, medium: str) -> dict[str, dict | str]:
    results: dict[str, dict | str] = {}

    # AniList
    anilist_path = DISCOVERY_DIR / "anilist" / f"{slug}_{medium}.json"
    raw = load_json(anilist_path)
    if raw:
        try:
            results["anilist"] = parse_anilist(raw)
        except Exception as e:
            results["anilist"] = f"ERROR: {e}"
    else:
        results["anilist"] = "NOT_FOUND"

    # Jikan
    jikan_path = DISCOVERY_DIR / "jikan" / f"{slug}.json"
    raw = load_json(jikan_path)
    if raw:
        try:
            results["jikan"] = parse_jikan(raw)
        except Exception as e:
            results["jikan"] = f"ERROR: {e}"
    else:
        results["jikan"] = "NOT_FOUND"

    # MangaUpdates (manga only)
    if medium == "manga":
        mu_path = DISCOVERY_DIR / "mangaupdates" / f"{slug}.json"
        raw = load_json(mu_path)
        if raw:
            try:
                results["mangaupdates"] = parse_mangaupdates(raw)
            except Exception as e:
                results["mangaupdates"] = f"ERROR: {e}"
        else:
            results["mangaupdates"] = "NOT_FOUND"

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

    # Print success/failure matrix
    print("\n=== Parser Success/Failure Matrix ===\n")
    print(f"{'Entry':<30} {'AniList':<14} {'Jikan':<14} {'MangaUpdates':<14}")
    print("-" * 72)
    successes = {"anilist": 0, "jikan": 0, "mangaupdates": 0}
    for key, parsed in sorted(results.items()):
        row = f"{key:<30}"
        for src in ["anilist", "jikan", "mangaupdates"]:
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

    # Print detailed field comparison
    print_field_matrix(results)


if __name__ == "__main__":
    main()
