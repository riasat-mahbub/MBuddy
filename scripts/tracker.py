#!/usr/bin/env python3
"""
tracker.py — manage a file-based tracker/ directory (bugs/features/issues).

Subcommands:
  init                          Scaffold a new tracker/ in the target repo
  new <type> "<name>"           Create a new entry (type: bug|feature|issue)
  close <path/to/entry.md>      Mark an entry CLOSED (optionally with a
                                 resolution note and links)
  rebuild                       Regenerate every index.md and README.md from
                                 the frontmatter in each entry file

The frontmatter in every entry file is the single source of truth. index.md
and README.md are always *derived* from it — never hand-edit the tables,
just run `rebuild` (new/close do this for you automatically).

Examples:
  python tracker.py init
  python tracker.py new bug "Autosave race condition" --tags autosave,race-condition
  python tracker.py new feature "Bulk PDF export" --status OPEN --tags pdf,export
  python tracker.py new issue "Manual save ADR" --status CLOSED --tags adr,architecture
  python tracker.py close tracker/bugs/001-autosave-race-condition.md \\
      --resolution "Debounced the save trigger and added a write lock." \\
      --links fix-commit=abc123
  python tracker.py rebuild
"""

import argparse
import re
import sys
from pathlib import Path

FIELD_ORDER = ["ID", "TYPE", "NAME", "SUMMARY", "STATUS", "TAGS", "LINKS"]
TYPE_TO_FOLDER = {"bug": "bugs", "feature": "features", "issue": "issues"}
KEY_COL_WIDTH = 16  # matches the alignment used in the spec/template

TEMPLATE_BODY = """## Description

Full details. For bugs: what happened, root cause.
For features: what it does, why it matters.
For issues: context, impact, resolution if applicable.
"""


# ---------------------------------------------------------------- helpers --

def slugify(name: str) -> str:
    slug = name.strip().lower()
    slug = re.sub(r"[^a-z0-9]+", "-", slug)
    return slug.strip("-")


def format_frontmatter(fields: dict) -> str:
    lines = ["---"]
    for key in FIELD_ORDER:
        value = fields.get(key, "")
        lines.append(f"{(key + ':').ljust(KEY_COL_WIDTH)}{value}")
    lines.append("---")
    return "\n".join(lines)


def parse_entry(path: Path) -> dict:
    """Parse frontmatter + body from an entry file. Returns dict with
    FIELD_ORDER keys (as strings) plus '_body' and '_path'."""
    text = path.read_text(encoding="utf-8")
    parts = text.split("---", 2)
    if len(parts) < 3:
        raise ValueError(f"{path} is missing '---' frontmatter delimiters")
    front, body = parts[1], parts[2]
    fields = {}
    for line in front.strip("\n").splitlines():
        if ":" not in line:
            continue
        key, value = line.split(":", 1)
        fields[key.strip().upper()] = value.strip()
    fields["_body"] = body.lstrip("\n")
    fields["_path"] = path
    return fields


def entry_files(folder: Path):
    """All entry files in a tracker subfolder, excluding index.md."""
    if not folder.exists():
        return []
    return sorted(
        p for p in folder.glob("*.md")
        if p.name.lower() != "index.md"
    )


def next_id(folder: Path) -> str:
    max_id = 0
    for p in entry_files(folder):
        try:
            fields = parse_entry(p)
            max_id = max(max_id, int(fields.get("ID", "0")))
        except (ValueError, TypeError):
            continue
    return f"{max_id + 1:03d}"


def find_tracker_root(start: Path) -> Path:
    """Walk upward from `start` looking for a tracker/ directory; fall back
    to ./tracker relative to start if none is found."""
    cur = start.resolve()
    for candidate in [cur] + list(cur.parents):
        maybe = candidate / "tracker"
        if maybe.is_dir():
            return maybe
    return start / "tracker"


# ------------------------------------------------------------- subcommands --

def cmd_init(args):
    root = Path(args.path) / "tracker" if args.path else Path("tracker")
    root.mkdir(parents=True, exist_ok=True)
    for folder in TYPE_TO_FOLDER.values():
        (root / folder).mkdir(exist_ok=True)

    template_path = root / "_template.md"
    if not template_path.exists():
        bundled_template = Path(__file__).parent.parent / "assets" / "_template.md"
        template_path.write_text(bundled_template.read_text(encoding="utf-8"), encoding="utf-8")

    rebuild_indexes(root)
    print(f"Initialized tracker at {root}/")
    print("Next: `python tracker.py new bug \"...\"` or seed it from git history "
          "(see SKILL.md).")


def cmd_new(args):
    root = find_tracker_root(Path.cwd())
    folder = root / TYPE_TO_FOLDER[args.type]
    folder.mkdir(parents=True, exist_ok=True)

    entry_id = next_id(folder)
    slug = slugify(args.name)
    filename = f"{entry_id}-{slug}.md"
    path = folder / filename

    fields = {
        "ID": entry_id,
        "TYPE": args.type,
        "NAME": args.name,
        "SUMMARY": args.summary or args.name,
        "STATUS": args.status,
        "TAGS": args.tags or "",
        "LINKS": args.links or "",
    }
    body = TEMPLATE_BODY
    if args.description:
        body = f"## Description\n\n{args.description}\n"

    path.write_text(format_frontmatter(fields) + "\n\n" + body, encoding="utf-8")
    rebuild_indexes(root)
    print(f"Created {path}")
    print("Fill in the Description section, then run `python tracker.py rebuild` "
          "if you edit it further by hand.")


def cmd_close(args):
    path = Path(args.entry)
    if not path.exists():
        sys.exit(f"No such entry: {path}")
    fields = parse_entry(path)
    fields["STATUS"] = "CLOSED"

    if args.links:
        existing = fields.get("LINKS", "")
        combined = ", ".join(x for x in [existing, args.links] if x)
        fields["LINKS"] = combined

    body = fields["_body"]
    if args.resolution:
        if "## Resolution" not in body:
            body = body.rstrip() + f"\n\n## Resolution\n\n{args.resolution}\n"
        else:
            body = body.rstrip() + f"\n\n{args.resolution}\n"

    out_fields = {k: fields.get(k, "") for k in FIELD_ORDER}
    path.write_text(format_frontmatter(out_fields) + "\n\n" + body.lstrip("\n"), encoding="utf-8")

    root = find_tracker_root(path.parent)
    rebuild_indexes(root)
    print(f"Closed {path}")


def build_index_table(folder: Path):
    rows = []
    open_count = closed_count = 0
    for p in entry_files(folder):
        f = parse_entry(p)
        status = f.get("STATUS", "").upper()
        if status == "OPEN":
            open_count += 1
        elif status == "CLOSED":
            closed_count += 1
        rows.append(
            f"| {f.get('ID', '?')} | [{f.get('NAME', p.stem)}]({p.name}) "
            f"| {status} | {f.get('TAGS', '')} |"
        )
    lines = ["| ID | Name | Status | Tags |", "|----|------|--------|------|"]
    lines.extend(rows if rows else ["| — | *(no entries yet)* | | |"])
    lines.append("")
    lines.append(f"**OPEN:** {open_count}  **CLOSED:** {closed_count}  **Total:** {open_count + closed_count}")
    return "\n".join(lines) + "\n", open_count, closed_count


def rebuild_indexes(root: Path):
    root.mkdir(parents=True, exist_ok=True)
    counts = {}
    for label, folder_name in TYPE_TO_FOLDER.items():
        folder = root / folder_name
        folder.mkdir(exist_ok=True)
        table, open_count, closed_count = build_index_table(folder)
        header = f"# {folder_name}/ index\n\n"
        (folder / "index.md").write_text(header + table, encoding="utf-8")
        counts[folder_name] = (open_count, closed_count)

    dash_rows = []
    tot_open = tot_closed = 0
    for folder_name in TYPE_TO_FOLDER.values():
        o, c = counts[folder_name]
        tot_open += o
        tot_closed += c
        dash_rows.append(f"| [{folder_name}/]({folder_name}/index.md) | {o} | {c} | {o + c} |")
    dash_rows.append(f"| **Total** | **{tot_open}** | **{tot_closed}** | **{tot_open + tot_closed}** |")

    readme = (
        "# Project Tracker\n\n"
        "Single source of truth for project state — bugs, features, and "
        "cross-cutting issues. Replaces git log archaeology and a hand-maintained "
        "PLAN.md. Every entry lives in its own file under `bugs/`, `features/`, or "
        "`issues/`; the tables below and in each `index.md` are generated from "
        "those files' frontmatter by `scripts/tracker.py rebuild` — don't hand-edit them.\n\n"
        "| Folder | OPEN | CLOSED | Total |\n"
        "|--------|------|--------|-------|\n"
        + "\n".join(dash_rows) + "\n"
    )
    (root / "README.md").write_text(readme, encoding="utf-8")


def cmd_rebuild(args):
    root = find_tracker_root(Path.cwd())
    if not root.exists():
        sys.exit(f"No tracker/ found at or above {Path.cwd()} — run `init` first.")
    rebuild_indexes(root)
    print(f"Rebuilt indexes and README under {root}/")


# ------------------------------------------------------------------- main --

def main():
    parser = argparse.ArgumentParser(description="Manage a file-based tracker/ directory.")
    sub = parser.add_subparsers(dest="command", required=True)

    p_init = sub.add_parser("init", help="Scaffold a new tracker/ directory")
    p_init.add_argument("path", nargs="?", default=None, help="Repo root (default: cwd)")
    p_init.set_defaults(func=cmd_init)

    p_new = sub.add_parser("new", help="Create a new entry")
    p_new.add_argument("type", choices=TYPE_TO_FOLDER.keys())
    p_new.add_argument("name")
    p_new.add_argument("--summary", default=None)
    p_new.add_argument("--status", default="OPEN", choices=["OPEN", "CLOSED"])
    p_new.add_argument("--tags", default="")
    p_new.add_argument("--links", default="")
    p_new.add_argument("--description", default=None)
    p_new.set_defaults(func=cmd_new)

    p_close = sub.add_parser("close", help="Mark an entry CLOSED")
    p_close.add_argument("entry", help="Path to the entry .md file")
    p_close.add_argument("--resolution", default=None)
    p_close.add_argument("--links", default="", help="Extra LINKS to append, e.g. fix-commit=abc123")
    p_close.set_defaults(func=cmd_close)

    p_rebuild = sub.add_parser("rebuild", help="Regenerate all index.md files and README.md")
    p_rebuild.set_defaults(func=cmd_rebuild)

    args = parser.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
