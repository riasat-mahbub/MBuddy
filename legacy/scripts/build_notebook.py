#!/usr/bin/env python3
"""Build cross_source_analysis.ipynb using nbformat."""

import sys
import json
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import nbformat as nbf

nb = nbf.v4.new_notebook()
nb.metadata = {
    "kernelspec": {"display_name": "Python 3", "language": "python", "name": "python3"},
    "language_info": {"name": "python", "version": "3.14.6"},
}

def add_code(source):
    nb.cells.append(nbf.v4.new_code_cell(source))

def add_md(source):
    nb.cells.append(nbf.v4.new_markdown_cell(source))


# ═══════════════════════════════════════════════════════════════════════════
# Cell 1: Imports & Helpers
# ═══════════════════════════════════════════════════════════════════════════

add_md("# Cross-Source Data Analysis\nInteractive notebook for comparing AniList, Kitsu, MangaUpdates, and MAL across 43 seed entries.")

add_code(r"""
import sys, json
from pathlib import Path
from collections import Counter, defaultdict

sys.path.insert(0, "/home/riasat/Projects/MBuddy")

from legacy.ingestion.seed_entries import SEED_ENTRIES
from legacy.ingestion.test_parsers import run_parsers, DISCOVERY_DIR

import plotly.graph_objects as go
from plotly.subplots import make_subplots
import plotly.io as pio
from IPython.display import display, HTML
import ipywidgets as widgets

# ── Constants ──────────────────────────────────────────────────────────────
SOURCES = ["anilist", "mangaupdates", "kitsu", "mal"]
TAG_SOURCES = ["anilist", "mangaupdates", "kitsu"]
SRC_COLORS = {"anilist": "#e94560", "mangaupdates": "#f5c518", "kitsu": "#0f3460", "mal": "#4caf50"}

MAINSTREAM_SLUGS = {
    "frieren", "vinland-saga", "berserk", "one-piece", "solo-leveling",
    "monster", "fullmetal-alchemist", "attack-on-titan", "made-in-abyss", "death-note",
}

DEMOGRAPHIC_KEYWORDS = {"shounen", "shonen", "seinen", "shoujo", "shojo", "josei", "kodomomuke", "kids", "children"}

KITSU_FIELDS = [
    "genres", "tags", "characters", "staff", "mediaRelationships",
    "mappings", "ratingFrequencies", "favoritesCount", "userCount",
    "youtubeVideoId", "ageRatingGuide", "endDate", "abbreviatedTitles",
    "slug", "coverImage",
]

KEY_TO_NAME = {}
for e in SEED_ENTRIES:
    KEY_TO_NAME[f"{e.slug}_{e.medium}"] = f"{e.name} ({e.medium})"
NAME_TO_KEY = {v: k for k, v in KEY_TO_NAME.items()}


# ── Helpers ────────────────────────────────────────────────────────────────
def normalize_title(t: str) -> str:
    t = t.lower().strip()
    for suffix in [" (tv)", " (manga)", " (anime)", " (movie)", " (film)"]:
        if t.endswith(suffix):
            t = t[:-len(suffix)]
    return t.rstrip(".! ")

def jaccard(a: set, b: set) -> float:
    return len(a & b) / len(a | b) if a or b else 0.0

def parse_tag_name(tag_dict):
    name = tag_dict.get("name") or ""
    if not name and isinstance(tag_dict, dict):
        name = tag_dict.get("category", "")
    return name

def get_tag_counts(parsed):
    a = len([t for t in (parsed.get("anilist", {}).get("tags") or []) if parse_tag_name(t)]) if isinstance(parsed.get("anilist"), dict) else 0
    m = len([t for t in (parsed.get("mangaupdates", {}).get("tags") or []) if parse_tag_name(t)]) if isinstance(parsed.get("mangaupdates"), dict) else 0
    k = len([t for t in (parsed.get("kitsu", {}).get("tags") or []) if parse_tag_name(t)]) if isinstance(parsed.get("kitsu"), dict) else 0
    return a, m, k

def get_tag_set(parsed, source):
    tags = parsed.get(source, {}).get("tags") or [] if isinstance(parsed.get(source), dict) else []
    return {normalize_title(parse_tag_name(t)) for t in tags if parse_tag_name(t)}

def get_score(parsed):
    for src in ["anilist", "mal", "kitsu", "mangaupdates"]:
        if isinstance(parsed.get(src), dict):
            s = parsed[src].get("score")
            if s is not None:
                return s
    return None

def get_anilist_score(parsed):
    if isinstance(parsed.get("anilist"), dict):
        return parsed["anilist"].get("score")
    return None

def get_tag_count(parsed):
    return sum(
        len([t for t in (parsed.get(src, {}).get("tags") or []) if parse_tag_name(t)])
        for src in TAG_SOURCES if isinstance(parsed.get(src), dict)
    )

def classify_entries():
    slugs = sorted(set(e.slug for e in SEED_ENTRIES))
    pairs, anime_only, manga_only = [], [], []
    for slug in slugs:
        mediums = {e.medium for e in SEED_ENTRIES if e.slug == slug}
        if "anime" in mediums and "manga" in mediums:
            pairs.append(slug)
        elif "anime" in mediums:
            anime_only.append(slug)
        else:
            manga_only.append(slug)
    return pairs, anime_only, manga_only

def compute_tag_frequencies(all_results, entry_keys):
    counter = Counter()
    for key_ in entry_keys:
        parsed = all_results.get(key_, {})
        for src in TAG_SOURCES:
            if isinstance(parsed.get(src), dict):
                for t in (parsed[src].get("tags") or []):
                    name = parse_tag_name(t)
                    if name:
                        counter[name.lower().strip()] += 1
    return counter

def load_raw(source, slug, medium):
    fname_map = {
        "anilist": f"{slug}_{medium}.json",
        "mangaupdates": f"{slug}.json",
        "kitsu": f"{slug}_{medium}.json",
        "mal": f"{slug}_{medium}.json",
    }
    fname = fname_map.get(source)
    if not fname:
        return None
    path = DISCOVERY_DIR / source / fname
    if not path.exists():
        return None
    with open(path) as f:
        return json.load(f)

def get_anilist_recs(slug, medium):
    raw = load_raw("anilist", slug, medium)
    if not raw:
        return set()
    return {
        normalize_title(e.get("node", {}).get("mediaRecommendation", {}).get("title", {}).get("english")
                        or e.get("node", {}).get("mediaRecommendation", {}).get("title", {}).get("romaji", "")
                        or "")
        for e in raw.get("recommendations", {}).get("edges", [])
        if e.get("node", {}).get("mediaRecommendation", {}).get("title")
    }

def get_mal_recs(slug, medium):
    raw = load_raw("mal", slug, medium)
    if not raw:
        return set()
    return {normalize_title(r.get("node", {}).get("title", "")) for r in raw.get("recommendations", [])}

def get_demographic_sources(parsed):
    demos = {}
    if isinstance(parsed.get("anilist"), dict):
        for t in (parsed["anilist"].get("tags") or []):
            tn = normalize_title(parse_tag_name(t))
            if tn in DEMOGRAPHIC_KEYWORDS:
                demos["anilist"] = tn
    if isinstance(parsed.get("mal"), dict):
        for g in (parsed["mal"].get("genres") or []):
            gn = normalize_title(g)
            if gn in DEMOGRAPHIC_KEYWORDS:
                demos["mal"] = gn
    if isinstance(parsed.get("mangaupdates"), dict):
        for t in (parsed["mangaupdates"].get("tags") or []):
            tn = normalize_title(parse_tag_name(t))
            if tn in DEMOGRAPHIC_KEYWORDS:
                demos["mangaupdates"] = tn
    return demos

def compute_kitsu_coverage_for(entries):
    counts = {f: 0 for f in KITSU_FIELDS}
    total = 0
    for entry in entries:
        raw = load_raw("kitsu", entry.slug, entry.medium)
        if not raw:
            continue
        total += 1
        attrs = raw.get("attributes", {})
        included = raw.get("included", [])
        if any(item.get("type") == "genres" for item in included):
            counts["genres"] += 1
        if any(item.get("type") == "categories" for item in included):
            counts["tags"] += 1
        if raw.get("_characters"): counts["characters"] += 1
        if raw.get("_staff"): counts["staff"] += 1
        if raw.get("_media_relationships"): counts["mediaRelationships"] += 1
        if raw.get("_mappings"): counts["mappings"] += 1
        if attrs.get("ratingFrequencies"): counts["ratingFrequencies"] += 1
        if attrs.get("favoritesCount") is not None: counts["favoritesCount"] += 1
        if attrs.get("userCount") is not None: counts["userCount"] += 1
        if attrs.get("youtubeVideoId"): counts["youtubeVideoId"] += 1
        if attrs.get("ageRatingGuide"): counts["ageRatingGuide"] += 1
        if attrs.get("endDate"): counts["endDate"] += 1
        if attrs.get("abbreviatedTitles"): counts["abbreviatedTitles"] += 1
        if attrs.get("slug"): counts["slug"] += 1
        cover = attrs.get("coverImage") or {}
        if cover.get("large") or cover.get("original"): counts["coverImage"] += 1
    return counts, total

def get_mu_user_recs(slug):
    raw = load_raw("mangaupdates", slug, "manga")
    if not raw:
        return 0
    return len(raw.get("recommendations") or [])

def get_entries_by_medium(medium):
    return [f"{e.slug}_{e.medium}" for e in SEED_ENTRIES if e.medium == medium]

def build_adaptation_pairs():
    pairs = {}
    for entry in SEED_ENTRIES:
        pairs.setdefault(entry.slug, {})[entry.medium] = entry
    return {s: m for s, m in pairs.items() if "anime" in m and "manga" in m}

print("Helpers loaded ✓")
""")


# ═══════════════════════════════════════════════════════════════════════════
# Cell 2: Parse Data
# ═══════════════════════════════════════════════════════════════════════════

add_code(r"""
print("Parsing all 43 seed entries...")
all_results = {}
for entry in SEED_ENTRIES:
    key = f"{entry.slug}_{entry.medium}"
    all_results[key] = run_parsers(entry.slug, entry.medium)
print(f"  Parsed {len(all_results)} entries")

tag_lookup = {}
for key, parsed in all_results.items():
    for src in TAG_SOURCES:
        if isinstance(parsed.get(src), dict):
            tag_lookup[f"{key}_{src}"] = parsed[src].get("tags") or []

pair_slugs, anime_only_slugs, manga_only_slugs = classify_entries()
print(f"  Pairs: {len(pair_slugs)} | Anime-only: {len(anime_only_slugs)} | Manga-only: {len(manga_only_slugs)}")
print(f"  Anime-only: {anime_only_slugs}")
print(f"  Manga-only: {manga_only_slugs}")
""")


# ═══════════════════════════════════════════════════════════════════════════
# Cell 3: Section 1 - Data Coverage
# ═══════════════════════════════════════════════════════════════════════════

add_md("## 1. Data Coverage")

add_code(r"""
# Coverage matrix
successes = {s: [] for s in SOURCES}
entries_by_source = {s: [] for s in SOURCES}

rows_html = '<table style="width:100%;font-size:0.8rem;border-collapse:collapse"><thead><tr>'
rows_html += '<th style="background:#0f3460;color:#f5c518;padding:4px 8px;text-align:left">Entry</th>'
for s in SOURCES:
    rows_html += f'<th style="background:#0f3460;color:#f5c518;padding:4px 8px">{s}</th>'
rows_html += '<th style="background:#0f3460;color:#f5c518;padding:4px 8px">Category</th></tr></thead><tbody>'

for key in sorted(all_results.keys()):
    parsed = all_results[key]
    name = KEY_TO_NAME.get(key, key)
    slug_ = key.rsplit("_", 1)[0]
    rows_html += f'<tr><td style="padding:4px 8px;font-family:monospace">{name}</td>'
    for src in SOURCES:
        val = parsed.get(src)
        if isinstance(val, dict):
            rows_html += '<td style="color:#4caf50;padding:4px 8px">✓</td>'
            entries_by_source[src].append(name)
        elif val == "NOT_FOUND":
            rows_html += '<td style="color:#666;padding:4px 8px">—</td>'
        else:
            rows_html += '<td style="color:#f44336;padding:4px 8px">✗</td>'
    cat = "pair" if slug_ in pair_slugs else ("anime-only" if slug_ in anime_only_slugs else "manga-only")
    color = "#0d47a1" if cat == "pair" else ("#e65100" if cat == "anime-only" else "#1b5e20")
    rows_html += f'<td style="padding:4px 8px"><span style="background:{color};color:#fff;padding:2px 6px;border-radius:4px;font-size:0.75rem">{cat}</span></td>'
    rows_html += "</tr>"
rows_html += "</tbody></table>"

# Summary badges
total = len(all_results)
rows_html += '<p style="margin-top:0.5rem">'
for src in SOURCES:
    n = len(entries_by_source[src])
    rows_html += f'<span style="background:#1b5e20;color:#a5d6a7;padding:2px 8px;border-radius:4px;font-size:0.75rem;margin-right:0.5rem">{src}: {n}/{total} ({n/total*100:.0f}%)</span> '
rows_html += '</p>'

display(HTML(rows_html))

# Pie charts
fig = make_subplots(rows=1, cols=3, specs=[[{"type": "pie"}]*3],
                    subplot_titles=("All Entries", "Manga", "Anime"))
colors = ["#e94560", "#f5c518", "#0f3460", "#4caf50"]

for col_idx, (label, src_counts) in enumerate([
    ("All", [len(entries_by_source[s]) for s in SOURCES]),
    ("Manga", [sum(1 for k in all_results if k.endswith("_manga") and isinstance(all_results[k].get(s), dict)) for s in SOURCES]),
    ("Anime", [sum(1 for k in all_results if k.endswith("_anime") and isinstance(all_results[k].get(s), dict)) for s in SOURCES]),
]):
    medium_total = sum(src_counts)
    labels = [s for s, c in zip(SOURCES, src_counts) if c > 0]
    values = [c for c in src_counts if c > 0]
    text = [f"{s}: {c}/{medium_total}" for s, c in zip(SOURCES, src_counts) if c > 0]
    fig.add_trace(go.Pie(
        labels=labels, values=values, marker=dict(colors=[colors[SOURCES.index(l)] for l in labels]),
        textinfo="label+percent", textposition="outside", hovertext=text,
        name=label,
    ), row=1, col=col_idx + 1)

fig.update_layout(
    title="Data Coverage per Source",
    paper_bgcolor="#1a1a2e", plot_bgcolor="#16213e",
    font=dict(color="#e0e0e0", family="system-ui"),
    height=350, showlegend=False,
    margin=dict(t=60, b=20, l=20, r=20),
)
fig.show()

# Drilldown dropdown
dropdown = widgets.Dropdown(options=list(entries_by_source.keys()), description="Source:")
drilldown_out = widgets.Output()

def on_drilldown(change):
    with drilldown_out:
        drilldown_out.clear_output()
        entries = entries_by_source[change["new"]]
        if entries:
            html = f"<p style='font-size:0.9rem;color:#f5c518'><b>{change['new']}</b>: {len(entries)} entries</p><ul style='columns:3;column-gap:1rem;font-size:0.85rem'>"
            for e in sorted(entries):
                html += f"<li style='list-style:none;padding:2px 0'>{e}</li>"
            html += "</ul>"
            display(HTML(html))

dropdown.observe(on_drilldown, names="value")
display(widgets.VBox([dropdown, drilldown_out]))
""")


# ═══════════════════════════════════════════════════════════════════════════
# Cell 4: Section 2 - Rec Overlap
# ═══════════════════════════════════════════════════════════════════════════

add_md("## 2. Recommendation Overlap")

add_code(r"""
# Stacked bar charts for manga and anime
def make_stacked_recs(medium_label):
    keys = get_entries_by_medium(medium_label)
    items = []
    for key in sorted(keys):
        slug_ = key.rsplit("_", 1)[0]
        a_recs = get_anilist_recs(slug_, medium_label)
        m_recs = get_mal_recs(slug_, medium_label)
        common = a_recs & m_recs
        a_only = a_recs - m_recs
        m_only = m_recs - a_recs
        items.append((KEY_TO_NAME.get(key, key), len(common), len(a_only), len(m_only)))

    labels = [i[0] for i in items]
    common_c = [i[1] for i in items]
    a_only_c = [i[2] for i in items]
    m_only_c = [i[3] for i in items]

    fig = go.Figure()
    fig.add_trace(go.Bar(name="Common", x=labels, y=common_c, marker_color="#4caf50",
                          text=common_c, textposition="inside", textfont=dict(color="#fff", size=9)))
    fig.add_trace(go.Bar(name="AniList Only", x=labels, y=a_only_c, marker_color="#e94560",
                          text=a_only_c, textposition="inside", textfont=dict(color="#fff", size=9)))
    fig.add_trace(go.Bar(name="MAL Only", x=labels, y=m_only_c, marker_color="#0f3460",
                          text=m_only_c, textposition="inside", textfont=dict(color="#aaa", size=9)))

    fig.update_layout(
        title=f"Rec Stack — {medium_label.capitalize()} (common / AL-only / MAL-only)",
        barmode="stack", xaxis_tickangle=-45, xaxis_tickfont=dict(size=8),
        yaxis_title="Rec Count",
        paper_bgcolor="#1a1a2e", plot_bgcolor="#16213e",
        font=dict(color="#e0e0e0", family="system-ui"),
        height=400, margin=dict(t=50, b=100, l=50, r=20),
        legend=dict(font=dict(size=10), orientation="h", y=1.12),
    )
    return fig

display(make_stacked_recs("manga"))
display(make_stacked_recs("anime"))

# Combined Jaccard bar
rows = []
for entry in SEED_ENTRIES:
    key = f"{entry.slug}_{entry.medium}"
    a_recs = get_anilist_recs(entry.slug, entry.medium)
    m_recs = get_mal_recs(entry.slug, entry.medium)
    j = jaccard(a_recs, m_recs)
    rows.append((key, entry.slug, entry.medium, j))

sorted_rows = sorted(rows, key=lambda r: r[2] + r[3])
labels = [KEY_TO_NAME.get(r[0], r[0]) for r in sorted_rows]
overlaps = [r[3] * 100 for r in sorted_rows]
colors = ["#e94560" if v == 0 else "#4caf50" for v in overlaps]
mean_j = sum(r[3] for r in rows) / len(rows) * 100 if rows else 0

fig = go.Figure(go.Bar(
    x=labels, y=overlaps, marker_color=colors,
    text=[f"{v:.1f}%" for v in overlaps], textposition="outside", textfont=dict(size=8),
))
fig.update_layout(
    title=f"AniList vs MAL Rec Jaccard % (combined, mean={mean_j:.1f}%)",
    xaxis_tickangle=-45, xaxis_tickfont=dict(size=8),
    yaxis_title="Jaccard %", yaxis_range=[0, 105],
    paper_bgcolor="#1a1a2e", plot_bgcolor="#16213e",
    font=dict(color="#e0e0e0", family="system-ui"),
    height=500, margin=dict(t=50, b=120, l=50, r=20), showlegend=False,
)
fig.show()
""")


# ═══════════════════════════════════════════════════════════════════════════
# Cell 5: Section 3 - Tag Explorer (dropdown → tags)
# ═══════════════════════════════════════════════════════════════════════════

add_md("## 3. Tag Explorer\nSelect an entry to see all its tags from AniList, MangaUpdates, and Kitsu. Font size = tag rank/votes. Border color indicates source.")

add_code(r"""
entry_names = sorted(KEY_TO_NAME.values())
entry_dropdown = widgets.Dropdown(options=entry_names, description="Entry:")
tag_output = widgets.Output()

def render_tags_html(key):
    parts = []
    for src in TAG_SOURCES:
        tags = tag_lookup.get(f"{key}_{src}", [])
        if not tags:
            parts.append(f'<div style="margin-bottom:1rem"><h3 style="color:{SRC_COLORS[src]}">{src} — no tags</h3></div>')
            continue

        scored = []
        for t in tags:
            name = t.get("name") or t.get("category") or "?"
            score = t.rank if t.rank else (t.votes if t.votes else 50)
            if src == "anilist":
                css_class = "border:1px solid rgba(233,69,96,0.4)"
            elif src == "mangaupdates":
                css_class = "border:1px solid rgba(245,197,24,0.4)"
            else:
                css_class = "border:1px solid rgba(144,202,249,0.2);color:#888"
            scored.append((name, score, css_class))

        scored.sort(key=lambda x: -x[1])
        html_items = []
        for name, score, css in scored:
            size = 0.7 + (score / 100) * 1.8
            if score >= 70:
                color = "#4caf50"
            elif score >= 40:
                color = "#f5c518"
            else:
                color = "#e94560"
            html_items.append(
                f'<span style="display:inline-block;padding:2px 8px;border-radius:4px;'
                f'{css};font-size:{size}rem;color:{color};margin:2px" title="score:{score}">{name}</span>'
            )
        parts.append(
            f'<div style="margin-bottom:1rem">'
            f'<h3 style="color:{SRC_COLORS[src]};margin:0 0 0.5rem">{src} — {len(tags)} tags</h3>'
            f'<div style="display:flex;flex-wrap:wrap;gap:0.25rem">{"".join(html_items)}</div></div>'
        )
    return "".join(parts)

def on_entry_change(change):
    with tag_output:
        tag_output.clear_output()
        name = change["new"]
        key = NAME_TO_KEY.get(name)
        if not key:
            return
        display(HTML(f"<h3 style='margin:0.5rem 0'>{name}</h3>"))
        display(HTML(render_tags_html(key)))

entry_dropdown.observe(on_entry_change, names="value")
display(widgets.VBox([entry_dropdown, tag_output]))
""")


# ═══════════════════════════════════════════════════════════════════════════
# Cell 6: Section 4 - Tag Overlap & Niche vs Mainstream
# ═══════════════════════════════════════════════════════════════════════════

add_md("## 4. Tag Overlap & Niche vs Mainstream")

add_code(r"""
# Stacked top-10 bars by source contribution
def make_top10_stacked(medium_label):
    keys = get_entries_by_medium(medium_label)
    source_counts = {src: Counter() for src in TAG_SOURCES}
    for key in keys:
        parsed = all_results.get(key, {})
        for src in TAG_SOURCES:
            if isinstance(parsed.get(src), dict):
                for t in (parsed[src].get("tags") or []):
                    name = parse_tag_name(t)
                    if name:
                        source_counts[src][name.lower().strip()] += 1

    all_counter = Counter()
    for c in source_counts.values():
        all_counter += c
    top10 = all_counter.most_common(10)
    top10_names = [t[0] for t in top10]

    fig = go.Figure()
    for src in TAG_SOURCES:
        vals = [source_counts[src].get(n, 0) for n in top10_names]
        fig.add_trace(go.Bar(name=src, x=top10_names, y=vals, marker_color=SRC_COLORS[src],
                             text=vals, textposition="inside", textfont=dict(color="#fff", size=9)))

    fig.update_layout(
        title=f"Top 10 Tags — {medium_label.capitalize()}", barmode="stack",
        xaxis_tickangle=-30, xaxis_tickfont=dict(size=9), yaxis_title="Occurrences",
        paper_bgcolor="#1a1a2e", plot_bgcolor="#16213e",
        font=dict(color="#e0e0e0", family="system-ui"),
        height=350, margin=dict(t=50, b=80, l=50, r=20),
        legend=dict(font=dict(size=10), orientation="h", y=1.12),
    )
    return fig

display(make_top10_stacked("manga"))
display(make_top10_stacked("anime"))
""")

add_code(r"""
# Niche vs Mainstream tag comparison
def make_niche_compare(medium_label):
    keys = get_entries_by_medium(medium_label)
    mainstream = [k for k in keys if k.rsplit("_", 1)[0] in MAINSTREAM_SLUGS]
    niche = [k for k in keys if k.rsplit("_", 1)[0] not in MAINSTREAM_SLUGS]

    main_freq = compute_tag_frequencies(all_results, mainstream)
    niche_freq = compute_tag_frequencies(all_results, niche)

    main_top = main_freq.most_common(15)
    niche_top = niche_freq.most_common(15)

    all_tags = set(list(main_freq.keys()) + list(niche_freq.keys()))
    diff = []
    for t in all_tags:
        m = main_freq.get(t, 0)
        n = niche_freq.get(t, 0)
        if m > 0 or n > 0:
            diff.append((t, m, n, m - n))
    diff.sort(key=lambda x: abs(x[3]), reverse=True)

    def render_table(title, items, bg_color):
        html = f'<div style="background:{bg_color};padding:0.75rem;border-radius:8px"><h4 style="color:#f5c518;margin:0 0 0.5rem">{title} (n={len(items)})</h4>'
        for name, count in items:
            html += f'<div style="display:flex;justify-content:space-between;padding:3px 0;border-bottom:1px solid #2a2a4a;font-size:0.8rem"><span>{name}</span><span style="color:#f5c518;font-weight:bold">{count}</span></div>'
        html += "</div>"
        return html

    def render_diff(items):
        html = '<div style="background:#16213e;padding:0.75rem;border-radius:8px"><h4 style="color:#f5c518;margin:0 0 0.5rem">Biggest Differences (Mainstream − Niche)</h4>'
        for name, m, n, d in items[:20]:
            color = "#4caf50" if d > 0 else "#f44336"
            html += f'<div style="display:flex;justify-content:space-between;padding:3px 0;border-bottom:1px solid #2a2a4a;font-size:0.8rem"><span>{name}</span><span style="color:{color};font-weight:bold">{d:+d}</span></div>'
        html += "</div>"
        return html

    grid = f"""
    <div style="display:grid;grid-template-columns:1fr 1fr 1fr;gap:0.75rem;margin-bottom:1rem">
        {render_table("Mainstream", main_top, "#0f3460")}
        {render_table("Niche", niche_top, "#1a1a2e")}
        {render_diff(diff)}
    </div>"""
    return display(HTML(grid))

make_niche_compare("manga")
make_niche_compare("anime")
""")


# ═══════════════════════════════════════════════════════════════════════════
# Cell 7: Section 5 - Kitsu Coverage
# ═══════════════════════════════════════════════════════════════════════════

add_md("## 5. Kitsu Field Coverage")

add_code(r"""
def make_kitsu_bar(medium_label, entries):
    counts, total = compute_kitsu_coverage_for(entries)
    if total == 0:
        print(f"No {medium_label} entries found")
        return

    fields = KITSU_FIELDS
    display_names = [f.replace("mediaRelationships", "Relations").replace("favoritesCount", "Favorites")
                     .replace("userCount", "Users").replace("youtubeVideoId", "YouTube")
                     .replace("ageRatingGuide", "Age Rating").replace("abbreviatedTitles", "Alt Titles")
                     .replace("coverImage", "Cover") for f in fields]
    pcts = [counts[f] / total * 100 for f in fields]
    raw = [counts[f] for f in fields]
    colors = ["#4caf50" if p >= 50 else "#f5c518" if p >= 20 else "#e94560" for p in pcts]

    fig = go.Figure(go.Bar(
        orientation="h", y=display_names, x=pcts, marker_color=colors,
        text=[f"{c}/{total} ({p:.0f}%)" for c, p in zip(raw, pcts)],
        textposition="outside", textfont=dict(size=9),
    ))
    fig.update_layout(
        title=f"Kitsu Coverage — {medium_label} ({total} entries)",
        xaxis_title="% Coverage", xaxis_range=[0, 110],
        yaxis_tickfont=dict(size=9),
        paper_bgcolor="#1a1a2e", plot_bgcolor="#16213e",
        font=dict(color="#e0e0e0", family="system-ui"),
        height=400, margin=dict(t=50, b=50, l=110, r=100),
    )
    return fig

manga_entries = [e for e in SEED_ENTRIES if e.medium == "manga"]
anime_entries = [e for e in SEED_ENTRIES if e.medium == "anime"]
display(make_kitsu_bar("Manga", manga_entries))
display(make_kitsu_bar("Anime", anime_entries))
""")


# ═══════════════════════════════════════════════════════════════════════════
# Cell 8: Section 6 - Anime Adaptations Deep Dive
# ═══════════════════════════════════════════════════════════════════════════

add_md("## 6. Anime Adaptations Deep Dive")

add_code(r"""
# Quality deltas
pairs = build_adaptation_pairs()
score_rows = []
for slug in sorted(pairs.keys()):
    a_key = f"{slug}_anime"
    m_key = f"{slug}_manga"
    a = get_anilist_score(all_results.get(a_key, {}))
    m = get_anilist_score(all_results.get(m_key, {}))
    if a is not None and m is not None:
        score_rows.append((slug, a, m, a - m))

slugs = [r[0] for r in score_rows]
a_scores = [r[1] for r in score_rows]
m_scores = [r[2] for r in score_rows]
deltas = [r[3] for r in score_rows]

annotations = []
for idx, (s, a, m, d) in enumerate(score_rows):
    color = "#e94560" if d < 0 else "#4caf50"
    y_pos = max(a, m) + 6
    annotations.append(dict(x=s, y=y_pos, text=f"Δ = {d:+d}", showarrow=True, arrowhead=1,
                           ax=-40, ay=-40, font=dict(color=color, size=12)))

fig = go.Figure()
fig.add_trace(go.Bar(name="Anime", x=slugs, y=a_scores, marker_color="#e94560",
                      text=a_scores, textposition="outside", textfont=dict(size=9)))
fig.add_trace(go.Bar(name="Manga", x=slugs, y=m_scores, marker_color="#f5c518",
                      text=m_scores, textposition="outside", textfont=dict(size=9)))
fig.update_layout(
    title="AniList Scores: Anime vs Manga (adaptation pairs)",
    xaxis_tickangle=-30, xaxis_tickfont=dict(size=9),
    yaxis_title="Score (0-100)", yaxis_range=[0, 115], barmode="group",
    paper_bgcolor="#1a1a2e", plot_bgcolor="#16213e",
    font=dict(color="#e0e0e0", family="system-ui"),
    height=450, margin=dict(t=50, b=80, l=50, r=20),
    annotations=annotations, legend=dict(font=dict(size=10), orientation="h", y=1.12),
)
fig.show()

# Berserk callout
berserk_a = get_anilist_score(all_results.get("berserk_anime", {}))
berserk_m = get_anilist_score(all_results.get("berserk_manga", {}))
if berserk_a is not None and berserk_m is not None:
    berserk_d = berserk_a - berserk_m
    display(HTML(
        f'<div style="background:#0f3460;border-left:4px solid #e94560;padding:0.75rem;border-radius:4px;margin:1rem 0">'
        f'<b>Berserk Quality Delta: {berserk_d:+d}</b><br>'
        f'Manga: <b>{berserk_m}</b> | Anime (2016): <b>{berserk_a}</b><br>'
        f'The most divergent adaptation — {abs(berserk_d)} points.</div>'
    ))
""")


# ═══════════════════════════════════════════════════════════════════════════
# Cell 9: Section 6 continued - Anime-original vs Adapted, Manga-only vs Adapted
# ═══════════════════════════════════════════════════════════════════════════

add_code(r"""
# Anime-original vs Adapted Anime tag comparison
adapted_anime_keys = [f"{s}_anime" for s in pair_slugs]
anime_only_keys = [f"{s}_anime" for s in anime_only_slugs]
adapted_manga_keys = [f"{s}_manga" for s in pair_slugs]
manga_only_keys = [f"{s}_manga" for s in manga_only_slugs]

def render_type_compare(label_a, keys_a, label_b, keys_b):
    freq_a = compute_tag_frequencies(all_results, keys_a)
    freq_b = compute_tag_frequencies(all_results, keys_b)

    top_a = freq_a.most_common(10)
    top_b = freq_b.most_common(10)

    all_tags = set(list(freq_a.keys()) + list(freq_b.keys()))
    diff = []
    for t in all_tags:
        ca = freq_a.get(t, 0)
        cb = freq_b.get(t, 0)
        if ca > 0 or cb > 0:
            diff.append((t, ca, cb, ca - cb))
    diff.sort(key=lambda x: abs(x[3]), reverse=True)

    def table(title, items):
        h = f'<div style="background:#16213e;padding:0.75rem;border-radius:8px;max-height:350px;overflow-y:auto"><h4 style="color:#f5c518;margin:0 0 0.5rem">{title}</h4>'
        for name, count in items:
            h += f'<div style="display:flex;justify-content:space-between;padding:3px 0;border-bottom:1px solid #2a2a4a;font-size:0.8rem"><span>{name}</span><span style="color:#f5c518;font-weight:bold">{count}</span></div>'
        h += "</div>"
        return h

    h = f'<div style="display:grid;grid-template-columns:1fr 1fr 1fr;gap:0.75rem;margin:0.5rem 0">'
    h += table(f"{label_a} ({len(keys_a)})", top_a)
    h += table(f"{label_b} ({len(keys_b)})", top_b)
    h += '<div style="background:#16213e;padding:0.75rem;border-radius:8px"><h4 style="color:#f5c518;margin:0 0 0.5rem">Biggest Diff</h4>'
    for name, ca, cb, d in diff[:15]:
        color = "#4caf50" if d > 0 else "#f44336"
        h += f'<div style="display:flex;justify-content:space-between;padding:3px 0;border-bottom:1px solid #2a2a4a;font-size:0.8rem"><span>{name}</span><span style="color:{color};font-weight:bold">{d:+d}</span></div>'
    h += "</div></div>"
    return display(HTML(h))

display(HTML("<h4 style='color:#e94560;margin-top:1rem'>Anime Originals vs Adapted Anime</h4>"))
render_type_compare("Anime Originals", anime_only_keys, "Adapted Anime", adapted_anime_keys)

display(HTML("<h4 style='color:#e94560;margin-top:1rem'>Manga-only vs Adapted Manga</h4>"))
render_type_compare("Manga-only", manga_only_keys, "Adapted Manga", adapted_manga_keys)
""")


# ═══════════════════════════════════════════════════════════════════════════
# Cell 10: Section 7 - Demographics + Section 8 - MU Recs
# ═══════════════════════════════════════════════════════════════════════════

add_md("## 7. Demographic Consistency & 8. MU User Recommendations")

add_code(r"""
# Demographics table
demo_rows = []
for entry in SEED_ENTRIES:
    key = f"{entry.slug}_{entry.medium}"
    parsed = all_results.get(key, {})
    demos = get_demographic_sources(parsed)
    if demos:
        vals = list(demos.values())
        if len(set(vals)) == 1 and len(vals) > 1:
            status = "✓ Agree"
        elif len(vals) > 1:
            status = "✗ Conflict"
        else:
            status = "— Single"
        demo_rows.append((KEY_TO_NAME.get(key, key), demos, status))

html = '<div style="max-height:400px;overflow-y:auto">'
html += '<table style="width:100%;font-size:0.8rem;border-collapse:collapse"><thead><tr>'
for h in ["Entry", "AniList", "MAL", "MU", "Status"]:
    html += f'<th style="background:#0f3460;color:#f5c518;padding:4px 8px;text-align:left">{h}</th>'
html += '</tr></thead><tbody>'
for name, demos, status in demo_rows:
    color = "#4caf50" if "Agree" in status else ("#f44336" if "Conflict" in status else "#666")
    html += f'<tr><td style="padding:4px 8px">{name}</td>'
    html += f'<td style="padding:4px 8px">{demos.get("anilist", "—")}</td>'
    html += f'<td style="padding:4px 8px">{demos.get("mal", "—")}</td>'
    html += f'<td style="padding:4px 8px">{demos.get("mangaupdates", "—")}</td>'
    html += f'<td style="color:{color};padding:4px 8px;font-weight:bold">{status}</td></tr>'
html += '</tbody></table></div>'
display(HTML(html))

# MU User Recommendations
mu_counts = []
for entry in SEED_ENTRIES:
    if entry.medium == "manga":
        key = f"{entry.slug}_{entry.medium}"
        count = get_mu_user_recs(entry.slug)
        mu_counts.append((KEY_TO_NAME.get(key, key), count))

mu_counts.sort(key=lambda x: x[1])
fig = go.Figure(go.Bar(
    x=[m[0] for m in mu_counts], y=[m[1] for m in mu_counts],
    marker_color=["#4caf50" if c > 5 else "#f5c518" if c > 0 else "#e94560" for c in [m[1] for m in mu_counts]],
    text=[m[1] for m in mu_counts], textposition="outside", textfont=dict(size=9),
))
fig.update_layout(
    title="MU User Recommendations (manga only)",
    xaxis_tickangle=-45, xaxis_tickfont=dict(size=8),
    yaxis_title="Rec Count",
    paper_bgcolor="#1a1a2e", plot_bgcolor="#16213e",
    font=dict(color="#e0e0e0", family="system-ui"),
    height=400, margin=dict(t=50, b=120, l=50, r=20),
)
fig.show()
""")


# ═══════════════════════════════════════════════════════════════════════════
# Cell 11: Export to HTML
# ═══════════════════════════════════════════════════════════════════════════

add_md("## Export")

add_code(r"""
# Regenerate the generate_report.py output for HTML export
output_path = Path("/home/riasat/Projects/MBuddy/docs/cross_source_report.html")
print(f"Export HTML: run  python -m ingestion.generate_report  to regenerate.")
print(f"  Output: {output_path}")
print(f"  Notebook data summary:")
print(f"    Total entries: {len(all_results)}")
print(f"    Tag entries: {len(tag_lookup)}")
print(f"    Adaptation pairs: {len(pair_slugs)}")
print(f"    Anime-only: {len(anime_only_slugs)}")
print(f"    Manga-only: {len(manga_only_slugs)}")
print(f"    AniList coverage: {sum(1 for k in all_results if isinstance(all_results[k].get('anilist'), dict))}/{len(all_results)}")
print(f"    Kitsu coverage: {sum(1 for k in all_results if isinstance(all_results[k].get('kitsu'), dict))}/{len(all_results)}")
print(f"    MU coverage: {sum(1 for k in all_results if isinstance(all_results[k].get('mangaupdates'), dict))}/{len(all_results)}")
""")


# ═══════════════════════════════════════════════════════════════════════════
# Write notebook
# ═══════════════════════════════════════════════════════════════════════════

nb.cells = cells
out_path = Path("/home/riasat/Projects/MBuddy/notebooks/cross_source_analysis.ipynb")
out_path.parent.mkdir(parents=True, exist_ok=True)
with open(out_path, "w") as f:
    nbf.write(nb, f)

print(f"Notebook written to: {out_path}")
print(f"Cells: {len(nb.cells)}")
