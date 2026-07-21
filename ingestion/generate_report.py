#!/usr/bin/env python3
"""Generate self-contained Plotly.js HTML cross-source report — Phase 0.5."""

import json
import os
import sys
from collections import Counter, defaultdict
from pathlib import Path

sys.path.insert(0, "/home/riasat/Projects/MBuddy")

from ingestion.seed_entries import SEED_ENTRIES
from ingestion.parsers.test_parsers import run_parsers, DISCOVERY_DIR

OUTPUT_PATH = Path("/home/riasat/Projects/MBuddy/docs/cross_source_report.html")

MAINSTREAM_SLUGS = {
    "frieren", "vinland-saga", "berserk", "one-piece", "solo-leveling",
    "monster", "fullmetal-alchemist", "attack-on-titan", "made-in-abyss", "death-note",
}
SOURCES = ["anilist", "mangaupdates", "kitsu", "mal"]

KEY_TO_NAME = {}
for e in SEED_ENTRIES:
    KEY_TO_NAME[f"{e.slug}_{e.medium}"] = f"{e.name} ({e.medium})"
NAME_TO_KEY = {v: k for k, v in KEY_TO_NAME.items()}


def entry_name(slug, medium):
    return KEY_TO_NAME.get(f"{slug}_{medium}", f"{slug} ({medium})")


def display_key(key):
    return KEY_TO_NAME.get(key, key)


def load_raw(source: str, slug: str, medium: str) -> dict | None:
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
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def normalize_title(t: str) -> str:
    t = t.lower().strip()
    for suffix in [" (tv)", " (manga)", " (anime)", " (movie)", " (film)"]:
        if t.endswith(suffix):
            t = t[:-len(suffix)]
    t = t.rstrip(".! ")
    return t


def jaccard(a: set, b: set) -> float:
    if not a and not b:
        return 0.0
    return len(a & b) / len(a | b)


def escape_html(s):
    if s is None:
        return ""
    s = str(s)
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace('"', "&quot;")


def parse_tag_name(tag_dict):
    name = tag_dict.get("name") or ""
    if not name and isinstance(tag_dict, dict):
        name = tag_dict.get("category", "")
    return name


# ── parsing ──────────────────────────────────────────────────────────────

def parse_all():
    all_results = {}
    for entry in SEED_ENTRIES:
        key = f"{entry.slug}_{entry.medium}"
        parsed = run_parsers(entry.slug, entry.medium)
        all_results[key] = parsed
    return all_results


# ── rec overlap ──────────────────────────────────────────────────────────

def get_anilist_recs(slug, medium):
    raw = load_raw("anilist", slug, medium)
    if not raw:
        return set()
    edges = raw.get("recommendations", {}).get("edges", [])
    titles = set()
    for e in edges:
        node = e.get("node", {})
        rec = node.get("mediaRecommendation")
        if rec is None:
            continue
        t = rec.get("title")
        if t is None:
            continue
        title = t.get("english") or t.get("romaji") or ""
        if title:
            titles.add(normalize_title(title))
    return titles


def get_mal_recs(slug, medium):
    raw = load_raw("mal", slug, medium)
    if not raw:
        return set()
    recs = raw.get("recommendations", [])
    titles = set()
    for r in recs:
        node = r.get("node", {})
        title = node.get("title", "")
        if title:
            titles.add(normalize_title(title))
    return titles


def compute_rec_overlaps(all_results):
    rows = []
    for entry in SEED_ENTRIES:
        key = f"{entry.slug}_{entry.medium}"
        anilist_recs = get_anilist_recs(entry.slug, entry.medium)
        mal_recs = get_mal_recs(entry.slug, entry.medium)
        j = jaccard(anilist_recs, mal_recs)
        rows.append((key, entry.slug, entry.medium, anilist_recs, mal_recs, j))
    return rows


def compute_stacked_recs(all_results):
    rows = []
    for entry in SEED_ENTRIES:
        key = f"{entry.slug}_{entry.medium}"
        a_recs = get_anilist_recs(entry.slug, entry.medium)
        m_recs = get_mal_recs(entry.slug, entry.medium)
        common = a_recs & m_recs
        a_only = a_recs - m_recs
        m_only = m_recs - a_recs
        rows.append((key, len(common), len(a_only), len(m_only)))
    return rows


# ── tags ─────────────────────────────────────────────────────────────────

def get_tag_counts(parsed):
    anilist_count = 0
    mu_count = 0
    kitsu_count = 0
    if isinstance(parsed.get("anilist"), dict):
        anilist_count = len([t for t in (parsed["anilist"].get("tags") or []) if parse_tag_name(t)])
    if isinstance(parsed.get("mangaupdates"), dict):
        mu_count = len([t for t in (parsed["mangaupdates"].get("tags") or []) if parse_tag_name(t)])
    if isinstance(parsed.get("kitsu"), dict):
        kitsu_count = len([t for t in (parsed["kitsu"].get("tags") or []) if parse_tag_name(t)])
    return anilist_count, mu_count, kitsu_count


def get_tag_set(parsed, source):
    if not isinstance(parsed.get(source), dict):
        return set()
    tags = parsed[source].get("tags") or []
    return {normalize_title(parse_tag_name(t)) for t in tags if parse_tag_name(t)}


def compute_tag_overlaps(all_results):
    rows = []
    for entry in SEED_ENTRIES:
        key = f"{entry.slug}_{entry.medium}"
        parsed = all_results.get(key, {})
        anilist_tags = get_tag_set(parsed, "anilist")
        mu_tags = get_tag_set(parsed, "mangaupdates")
        kitsu_tags = get_tag_set(parsed, "kitsu")
        j_anilist_mu = jaccard(anilist_tags, mu_tags)
        j_anilist_kitsu = jaccard(anilist_tags, kitsu_tags)
        rows.append((key, anilist_tags, mu_tags, kitsu_tags, j_anilist_mu, j_anilist_kitsu))
    return rows


def build_tag_lookup(all_results):
    lookup = {}
    for key, parsed in all_results.items():
        for src in SOURCES:
            if isinstance(parsed.get(src), dict):
                tags = parsed[src].get("tags") or []
                lookup[f"{key}_{src}"] = tags
    return lookup


def compute_tag_frequencies(all_results, entry_keys):
    counter = Counter()
    for key_ in entry_keys:
        parsed = all_results.get(key_, {})
        for src in ["anilist", "mangaupdates", "kitsu"]:
            if isinstance(parsed.get(src), dict):
                for t in (parsed[src].get("tags") or []):
                    name = parse_tag_name(t)
                    if name:
                        counter[name.lower().strip()] += 1
    return counter


# ── Kitsu coverage ──────────────────────────────────────────────────────

KITSU_FIELDS = [
    "genres", "tags", "characters", "staff", "mediaRelationships",
    "mappings", "ratingFrequencies", "favoritesCount", "userCount",
    "youtubeVideoId", "ageRatingGuide", "endDate", "abbreviatedTitles",
    "slug", "coverImage",
]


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
        if raw.get("_characters"):
            counts["characters"] += 1
        if raw.get("_staff"):
            counts["staff"] += 1
        if raw.get("_media_relationships"):
            counts["mediaRelationships"] += 1
        if raw.get("_mappings"):
            counts["mappings"] += 1
        if attrs.get("ratingFrequencies"):
            counts["ratingFrequencies"] += 1
        if attrs.get("favoritesCount") is not None:
            counts["favoritesCount"] += 1
        if attrs.get("userCount") is not None:
            counts["userCount"] += 1
        if attrs.get("youtubeVideoId"):
            counts["youtubeVideoId"] += 1
        if attrs.get("ageRatingGuide"):
            counts["ageRatingGuide"] += 1
        if attrs.get("endDate"):
            counts["endDate"] += 1
        if attrs.get("abbreviatedTitles"):
            counts["abbreviatedTitles"] += 1
        if attrs.get("slug"):
            counts["slug"] += 1
        cover = attrs.get("coverImage") or {}
        if cover.get("large") or cover.get("original"):
            counts["coverImage"] += 1
    return counts, total


# ── niche / mainstream ──────────────────────────────────────────────────

def get_tag_count(parsed):
    total = 0
    for src in ["anilist", "mangaupdates", "kitsu"]:
        if isinstance(parsed.get(src), dict):
            total += len([t for t in (parsed[src].get("tags") or []) if parse_tag_name(t)])
    return total


def get_score(parsed):
    for src in ["anilist", "mal", "kitsu", "mangaupdates"]:
        if isinstance(parsed.get(src), dict):
            s = parsed[src].get("score")
            if s is not None:
                return s
    return None


# ── demographic ─────────────────────────────────────────────────────────

DEMOGRAPHIC_KEYWORDS = {"shounen", "shonen", "seinen", "shoujo", "shojo", "josei", "kodomomuke", "kids", "children"}


def get_demographic_sources(parsed):
    demos = {}
    if isinstance(parsed.get("anilist"), dict):
        tags = parsed["anilist"].get("tags") or []
        for t in tags:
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


# ── MU user recs ────────────────────────────────────────────────────────

def get_mu_user_recs(slug):
    raw = load_raw("mangaupdates", slug, "manga")
    if not raw:
        return 0
    recs = raw.get("recommendations") or []
    return len(recs)


# ── adaptation ──────────────────────────────────────────────────────────

def get_anilist_score(parsed):
    if isinstance(parsed.get("anilist"), dict):
        return parsed["anilist"].get("score")
    return None


def build_adaptation_pairs():
    pairs = {}
    for entry in SEED_ENTRIES:
        pairs.setdefault(entry.slug, {})[entry.medium] = entry
    return {s: m for s, m in pairs.items() if "anime" in m and "manga" in m}


def classify_entries():
    slugs = sorted(set(e.slug for e in SEED_ENTRIES))
    pairs = []
    anime_only = []
    manga_only = []
    for slug in slugs:
        mediums = {e.medium for e in SEED_ENTRIES if e.slug == slug}
        if "anime" in mediums and "manga" in mediums:
            pairs.append(slug)
        elif "anime" in mediums:
            anime_only.append(slug)
        else:
            manga_only.append(slug)
    return pairs, anime_only, manga_only


# ── entry helpers ───────────────────────────────────────────────────────

def get_entries_by_medium(medium):
    return [f"{e.slug}_{e.medium}" for e in SEED_ENTRIES if e.medium == medium]


# ── CSS ──────────────────────────────────────────────────────────────────

PLOTLY_CDN = "https://cdn.plot.ly/plotly-2.35.2.min.js"

CSS = """
* { margin: 0; padding: 0; box-sizing: border-box; }
body { background: #1a1a2e; color: #e0e0e0; font-family: system-ui, -apple-system, sans-serif; padding: 2rem; }
h1 { text-align: center; font-size: 2rem; margin-bottom: 2rem; color: #e94560; }
h2 { font-size: 1.3rem; margin-bottom: 0.5rem; color: #f5c518; }
h3 { font-size: 1.1rem; margin: 0.75rem 0 0.25rem; color: #ccc; }
.card { background: #16213e; border-radius: 12px; box-shadow: 0 4px 20px rgba(0,0,0,0.4); padding: 1.5rem; margin-bottom: 2rem; }
.card p.subtitle { color: #aaa; font-size: 0.85rem; margin-bottom: 1rem; }
table { width: 100%; border-collapse: collapse; font-size: 0.8rem; margin-bottom: 1rem; }
th, td { padding: 4px 8px; text-align: left; border-bottom: 1px solid #2a2a4a; }
th { background: #0f3460; color: #f5c518; position: sticky; top: 0; }
td { font-family: "SF Mono", "Fira Code", monospace; }
td.ok { color: #4caf50; }
td.fail { color: #f44336; }
td.miss { color: #666; }
.chart { width: 100%; height: 500px; }
.chart-tall { height: 700px; }
.chart-wide { height: 400px; }
.chart-row { display: flex; gap: 1rem; flex-wrap: wrap; }
.chart-row > div { flex: 1; min-width: 280px; }
.grid-2 { display: grid; grid-template-columns: 1fr 1fr; gap: 1rem; }
.grid-3 { display: grid; grid-template-columns: 1fr 1fr 1fr; gap: 0.75rem; }
@media (max-width: 768px) { .grid-2, .grid-3 { grid-template-columns: 1fr; } }
.badge { display: inline-block; padding: 2px 8px; border-radius: 4px; font-size: 0.75rem; font-weight: 600; }
.badge-success { background: #1b5e20; color: #a5d6a7; }
.badge-warning { background: #e65100; color: #ffcc80; }
.badge-info { background: #0d47a1; color: #90caf9; }
.annotation { background: #0f3460; border-left: 4px solid #e94560; padding: 0.75rem; margin: 0.5rem 0; border-radius: 4px; font-size: 0.9rem; }
#wordcloud-container { margin-top: 1rem; padding: 1rem; background: #0f3460; border-radius: 8px; display: none; }
#wordcloud-label { font-size: 0.9rem; color: #f5c518; margin-bottom: 0.5rem; }
#wordcloud-tags { display: flex; flex-wrap: wrap; gap: 0.5rem; align-items: center; justify-content: center; }
.wc-tag { display: inline-block; padding: 2px 8px; border-radius: 4px; cursor: default; transition: transform 0.15s; }
.wc-tag:hover { transform: scale(1.15); }
.wc-tag-al { border: 1px solid rgba(233,69,96,0.3); }
.wc-tag-mu { border: 1px solid rgba(245,197,24,0.3); }
.wc-tag-kt { border: 1px solid rgba(144,202,249,0.3); color: #888; }
#coverage-drilldown { margin-top: 0.75rem; padding: 0.75rem; background: #0f3460; border-radius: 8px; display: none; }
#coverage-drilldown h3 { margin: 0 0 0.5rem; }
#coverage-drilldown ul { columns: 3; column-gap: 1.5rem; }
#coverage-drilldown li { list-style: none; padding: 2px 0; font-size: 0.85rem; }
.tag-compare-table { width: 100%; }
.tag-compare-table td { vertical-align: top; width: 50%; padding: 0.5rem; }
.tag-compare-table .tag-list { max-height: 400px; overflow-y: auto; }
.tag-compare-table .tag-item { display: flex; justify-content: space-between; padding: 3px 0; border-bottom: 1px solid #2a2a4a; font-size: 0.8rem; }
.tag-item .count { color: #f5c518; font-weight: bold; }
.section-divider { border: 0; height: 1px; background: linear-gradient(90deg, transparent, #e94560, transparent); margin: 1.5rem 0; }
"""


# ── HTML Builder ──────────────────────────────────────────────────────────

def build_html():
    html = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>Cross-Source Report — MBuddy</title>
<script src="{PLOTLY_CDN}"></script>
<style>{CSS}</style>
</head>
<body>
<div style="max-width:1400px;margin:0 auto">
<h1>Cross-Source Report — {len(all_results)} Seed Entries</h1>
"""
    html += section1()
    html += section2()
    html += section3()
    html += section4()
    html += section5()
    html += section6()
    html += section7()
    html += section8()
    html += """
</div>
<script>
"""
    html += build_js_data()
    html += section1_js()
    html += section2_js()
    html += section3_js()
    html += section4_js()
    html += section5_js()
    html += section6_js()
    html += section7_js()
    html += section8_js()
    html += wordcloud_js()
    html += """
</script>
</body>
</html>"""
    return html


# ── Section 1: Data Coverage ────────────────────────────────────────────

def section1():
    return """
<div class="card">
  <h2>1. Data Coverage</h2>
  <p class="subtitle">Click any pie slice to drill into individual entries per source. Combined, manga, and anime views.</p>
  <div id="coverage-table"></div>
  <div class="chart-row">
    <div id="coverage-all" class="chart chart-wide"></div>
    <div id="coverage-manga" class="chart chart-wide"></div>
    <div id="coverage-anime" class="chart chart-wide"></div>
  </div>
  <div id="coverage-drilldown"></div>
</div>
"""


def section1_js():
    successes = {s: 0 for s in SOURCES}
    by_source_entries = {s: [] for s in SOURCES}
    manga_successes = {s: 0 for s in SOURCES}
    anime_successes = {s: 0 for s in SOURCES}

    rows_html = "<table><thead><tr><th>Entry</th>"
    for s in SOURCES:
        rows_html += f"<th>{s}</th>"
    rows_html += "<th>Category</th></tr></thead><tbody>"

    for key in sorted(all_results.keys()):
        parsed = all_results[key]
        name = display_key(key)
        slug_ = key.rsplit("_", 1)[0]
        medium = key.rsplit("_", 1)[1]
        rows_html += f"<tr><td>{escape_html(name)}</td>"
        for src in SOURCES:
            val = parsed.get(src)
            if isinstance(val, dict):
                rows_html += '<td class="ok">&#10003;</td>'
                successes[src] += 1
                by_source_entries[src].append((name, slug_, medium))
                if medium == "manga":
                    manga_successes[src] += 1
                else:
                    anime_successes[src] += 1
            elif val == "NOT_FOUND":
                rows_html += '<td class="miss">—</td>'
            else:
                rows_html += '<td class="fail">&#10007;</td>'
        # Category badge
        pairs_list, anime_only_list, manga_only_list = classify_entries()
        if slug_ in pairs_list:
            cat = "pair"
        elif slug_ in anime_only_list:
            cat = "anime-only"
        else:
            cat = "manga-only"
        rows_html += f'<td><span class="badge {"badge-info" if cat == "pair" else "badge-warning" if cat == "anime-only" else "badge-success"}">{cat}</span></td>'
        rows_html += "</tr>"
    rows_html += "</tbody></table>"

    total = len(all_results)
    summary = "<p>"
    for src in SOURCES:
        pct = successes[src] / total * 100
        summary += f'<span class="badge badge-success">{src}: {successes[src]}/{total} ({pct:.0f}%)</span> '
    summary += "</p>"

    # JS data for drill-down
    entries_by_source_js = {}
    for s in SOURCES:
        entries_by_source_js[s] = [e[0] for e in by_source_entries[s]]

    manga_total = len(get_entries_by_medium("manga"))
    anime_total = len(get_entries_by_medium("anime"))

    return f"""
document.getElementById('coverage-table').innerHTML = `{rows_html}{summary}`;
var ENTRY_SRC = {json.dumps(entries_by_source_js)};
var srcs = {json.dumps(SOURCES)};
var allVals = {json.dumps([successes[s] for s in SOURCES])};
var mangaVals = {json.dumps([manga_successes[s] for s in SOURCES])};
var animeVals = {json.dumps([anime_successes[s] for s in SOURCES])};
var mangaTotal = {manga_total};
var animeTotal = {anime_total};
var colors = ['#e94560','#f5c518','#0f3460','#4caf50'];
function mkPie(divId, vals, total_, title_) {{
  var hasData = vals.map(function(v,i){{return {{v:v,l:srcs[i]}}}}).filter(function(x){{return x.v>0}});
  var labels = hasData.map(function(x){{return x.l+' ('+x.v+'/'+total_+')'}});
  var data_ = hasData.map(function(x){{return x.v}});
  var trace = [{{
    type: 'pie', labels: labels, values: data_,
    marker: {{colors: colors.slice(0, hasData.length)}},
    textinfo: 'label+percent', textposition: 'outside',
  }}];
  Plotly.newPlot(divId, trace, {{
    title: title_, paper_bgcolor: '#16213e', plot_bgcolor: '#16213e',
    font: {{color: '#e0e0e0', family: 'system-ui'}},
    margin: {{t: 40, b: 20, l: 20, r: 20}}, height: 320,
  }}, {{responsive: true}});
}}
mkPie('coverage-all', allVals, {total}, 'All Entries');
mkPie('coverage-manga', mangaVals, mangaTotal, 'Manga');
mkPie('coverage-anime', animeVals, animeTotal, 'Anime');

function drilldown(srcName) {{
  var entries = ENTRY_SRC[srcName] || [];
  var div = document.getElementById('coverage-drilldown');
  if (entries.length === 0) {{ div.style.display = 'none'; return; }}
  var html = '<h3>Entries with <span style=\"color:#f5c518\">' + srcName + '</span> data (' + entries.length + ')</h3><ul>';
  for (var i = 0; i < entries.length; i++) {{
    html += '<li>' + entries[i] + '</li>';
  }}
  html += '</ul>';
  div.innerHTML = html;
  div.style.display = 'block';
}}

document.getElementById('coverage-all').on('plotly_click', function(d) {{
  var label = d.points[0].label;
  var src = label.split(' ')[0];
  drilldown(src);
}});
document.getElementById('coverage-manga').on('plotly_click', function(d) {{
  var label = d.points[0].label;
  var src = label.split(' ')[0];
  drilldown(src);
}});
document.getElementById('coverage-anime').on('plotly_click', function(d) {{
  var label = d.points[0].label;
  var src = label.split(' ')[0];
  drilldown(src);
}});
"""


# ── Section 2: Recommendation Overlap ────────────────────────────────────

def section2():
    return """
<div class="card">
  <h2>2. Recommendation Overlap</h2>
  <p class="subtitle">Stacked bar: common recs (bottom, green) + unique per source (top). Side-by-side Jaccard combined.</p>
  <div class="chart-row">
    <div id="rec-stacked-manga" class="chart chart-wide"></div>
    <div id="rec-stacked-anime" class="chart chart-wide"></div>
  </div>
  <hr class="section-divider">
  <div id="rec-jaccard-combined" class="chart chart-tall"></div>
</div>
"""


def section2_js():
    stacked = compute_stacked_recs(all_results)
    rec_rows = compute_rec_overlaps(all_results)

    def stacked_js(medium_label):
        items = [(k, c, a, m) for k, c, a, m in stacked if k.endswith(f"_{medium_label}")]
        items.sort(key=lambda x: x[1] + x[2] + x[3])
        labels = [display_key(k) for k, _, _, _ in items]
        common = [c for _, c, _, _ in items]
        a_only = [a for _, _, a, _ in items]
        m_only = [m for _, _, _, m in items]
        return json.dumps(labels), json.dumps(common), json.dumps(a_only), json.dumps(m_only)

    manga_labels, manga_c, manga_a, manga_m = stacked_js("manga")
    anime_labels, anime_c, anime_a, anime_m = stacked_js("anime")

    sorted_rows = sorted(rec_rows, key=lambda r: r[5])
    j_labels = [display_key(r[0]) for r in sorted_rows]
    j_vals = [r[5] * 100 for r in sorted_rows]
    mean_j = (sum(r[5] for r in rec_rows) / len(rec_rows)) * 100 if rec_rows else 0

    return f"""
function mkStacked(divId, labels, common, aOnly, mOnly, title) {{
  var data = [
    {{type:'bar', name:'Common', x:labels, y:common, marker:{{color:'#4caf50'}},
      text:common, textposition:'inside', textfont:{{color:'#fff',size:9}}}},
    {{type:'bar', name:'AniList Only', x:labels, y:aOnly, marker:{{color:'#e94560'}},
      text:aOnly, textposition:'inside', textfont:{{color:'#fff',size:9}}}},
    {{type:'bar', name:'MAL Only', x:labels, y:mOnly, marker:{{color:'#0f3460'}},
      text:mOnly, textposition:'inside', textfont:{{color:'#aaa',size:9}}}},
  ];
  var layout = {{
    title: title, barmode:'stack',
    xaxis:{{tickangle:-45, tickfont:{{size:8}}}},
    yaxis:{{title:'Rec Count'}},
    paper_bgcolor:'#16213e', plot_bgcolor:'#16213e',
    font:{{color:'#e0e0e0', family:'system-ui'}},
    margin:{{t:40, b:100, l:50, r:20}},
    legend:{{font:{{size:10}}, orientation:'h', y:1.1}},
  }};
  Plotly.newPlot(divId, data, layout, {{responsive:true}});
}}
mkStacked('rec-stacked-manga', {manga_labels}, {manga_c}, {manga_a}, {manga_m}, 'Manga Recommendation Stack');
mkStacked('rec-stacked-anime', {anime_labels}, {anime_c}, {anime_a}, {anime_m}, 'Anime Recommendation Stack');

var jLabels = {json.dumps(j_labels)};
var jVals = {json.dumps(j_vals)};
var jColors = jVals.map(function(v){{return v===0?'#e94560':'#4caf50'}});
var jData = [{{
  type:'bar', x:jLabels, y:jVals, marker:{{color:jColors}},
  text:jVals.map(function(v){{return v.toFixed(1)+'%'}}),
  textposition:'outside', textfont:{{size:8}},
}}];
var jLayout = {{
  title: 'AniList vs MAL Rec Jaccard % (combined, mean={mean_j:.1f}%)',
  xaxis:{{tickangle:-45, tickfont:{{size:8}}}},
  yaxis:{{title:'Jaccard %', range:[0,105]}},
  paper_bgcolor:'#16213e', plot_bgcolor:'#16213e',
  font:{{color:'#e0e0e0', family:'system-ui'}},
  margin:{{t:50, b:120, l:50, r:20}}, showlegend:false,
}};
Plotly.newPlot('rec-jaccard-combined', jData, jLayout, {{responsive:true}});
"""


# ── Section 3: Tag Coverage + Word Cloud ────────────────────────────────

def section3():
    return """
<div class="card">
  <h2>3. Tag Coverage Matrix & Word Cloud</h2>
  <p class="subtitle">Click any cell to see the actual tags for that entry+source combination as a word cloud. Font size = tag rank/votes. AniList tags are <span style="color:#e94560">red-bordered</span>, MU tags are <span style="color:#f5c518">yellow-bordered</span>, Kitsu tags are gray.</p>
  <div class="grid-2">
    <div id="tag-matrix-manga" class="chart"></div>
    <div id="tag-matrix-anime" class="chart"></div>
  </div>
  <div id="wordcloud-container">
    <div id="wordcloud-label"></div>
    <div id="wordcloud-tags"></div>
  </div>
</div>
"""


def section3_js():
    manga_keys = sorted(get_entries_by_medium("manga"))
    anime_keys = sorted(get_entries_by_medium("anime"))

    def build_matrix(keys):
        rows = []
        for key in keys:
            parsed = all_results.get(key, {})
            a, m, k = get_tag_counts(parsed)
            total = a + m + k
            rows.append((display_key(key), a, m, k, total))
        rows.sort(key=lambda r: r[4])
        labels = [r[0] for r in rows]
        a_vals = [r[1] for r in rows]
        m_vals = [r[2] for r in rows]
        k_vals = [r[3] for r in rows]
        return labels, a_vals, m_vals, k_vals

    manga_labels, ma, mm, mk = build_matrix(manga_keys)
    anime_labels, aa, am, ak = build_matrix(anime_keys)

    def matrix_js(div_id, labels, al, mu, kt, title):
        return f"""
var {div_id}_labels = {json.dumps(labels)};
var {div_id}_al = {json.dumps(al)};
var {div_id}_mu = {json.dumps(mu)};
var {div_id}_kt = {json.dumps(kt)};
var {div_id}_data = [{{
  type:'heatmap', z:[{div_id}_al, {div_id}_mu, {div_id}_kt],
  y:['AniList Tags', 'MU Categories', 'Kitsu Categories'],
  x:{div_id}_labels,
  colorscale:[[0,'white'],[0.3,'yellow'],[0.6,'#2ecc40'],[1,'green']],
  showscale:true,
  hovertemplate:'<b>%{{y}}</b><br>%{{x}}: %{{z}} tags<extra></extra>',
  xgap:2, ygap:4,
}}];
var {div_id}_layout = {{
  title:'{title}',
  xaxis:{{tickangle:-45, tickfont:{{size:8}}}},
  yaxis:{{tickfont:{{size:10}}}},
  paper_bgcolor:'#16213e', plot_bgcolor:'#16213e',
  font:{{color:'#e0e0e0', family:'system-ui'}},
  margin:{{t:40, b:120, l:120, r:50}}, height:280,
}};
Plotly.newPlot('{div_id}', {div_id}_data, {div_id}_layout, {{responsive:true, displayModeBar:false}});

var srcMap_{div_id} = {{'AniList Tags':'anilist','MU Categories':'mangaupdates','Kitsu Categories':'kitsu'}};
document.getElementById('{div_id}').on('plotly_click', function(d) {{
  var displayName = d.points[0].x;
  var row = d.points[0].y;
  var src = srcMap_{div_id}[row];
  var key = NAME_TO_KEY[displayName];
  if (!key) return;
  showWordCloud(key, src);
}});
"""

    return matrix_js("tag-matrix-manga", manga_labels, ma, mm, mk, "Manga Tag Coverage") + \
           matrix_js("tag-matrix-anime", anime_labels, aa, am, ak, "Anime Tag Coverage")


# ── Section 4: Tag Overlap + Niche vs Mainstream ────────────────────────

def section4():
    return """
<div class="card">
  <h2>4. Tag Overlap & Niche vs Mainstream</h2>
  <p class="subtitle">Stacked top 10 tags by source contribution. Below: actual tag frequency comparison between mainstream and niche entries.</p>
  <div class="chart-row">
    <div id="top10-manga" class="chart chart-wide"></div>
    <div id="top10-anime" class="chart chart-wide"></div>
  </div>
  <hr class="section-divider">
  <h3>Niche vs Mainstream: Actual Tag Frequencies</h3>
  <div id="niche-compare"></div>
</div>
"""


def section4_js():
    def top10_stacked_js(medium_label):
        keys = get_entries_by_medium(medium_label)
        source_counts = {"anilist": Counter(), "mangaupdates": Counter(), "kitsu": Counter()}
        for key in keys:
            parsed = all_results.get(key, {})
            for src in ["anilist", "mangaupdates", "kitsu"]:
                if isinstance(parsed.get(src), dict):
                    for t in (parsed[src].get("tags") or []):
                        name = parse_tag_name(t)
                        if name:
                            source_counts[src][name.lower().strip()] += 1
        all_counter = Counter()
        for c in source_counts.values():
            all_counter += c
        top10_names = [t[0] for t in all_counter.most_common(10)]
        src_data = {}
        for src in ["anilist", "mangaupdates", "kitsu"]:
            src_data[src] = [source_counts[src].get(n, 0) for n in top10_names]
        labels = json.dumps(top10_names)
        al_vals = json.dumps(src_data["anilist"])
        mu_vals = json.dumps(src_data["mangaupdates"])
        kt_vals = json.dumps(src_data["kitsu"])
        return f"""
var t10_{medium_label}_labels = {labels};
var t10_{medium_label}_data = [
  {{type:'bar', name:'AniList', x:t10_{medium_label}_labels, y:{al_vals}, marker:{{color:'#e94560'}},
    text:{al_vals}, textposition:'inside', textfont:{{color:'#fff',size:9}}}},
  {{type:'bar', name:'MU', x:t10_{medium_label}_labels, y:{mu_vals}, marker:{{color:'#f5c518'}},
    text:{mu_vals}, textposition:'inside', textfont:{{color:'#000',size:9}}}},
  {{type:'bar', name:'Kitsu', x:t10_{medium_label}_labels, y:{kt_vals}, marker:{{color:'#0f3460'}},
    text:{kt_vals}, textposition:'inside', textfont:{{color:'#aaa',size:9}}}},
];
var t10_{medium_label}_layout = {{
  title:'Top 10 Tags — {medium_label.capitalize()}', barmode:'stack',
  xaxis:{{tickangle:-30, tickfont:{{size:9}}}},
  yaxis:{{title:'Occurrences'}},
  paper_bgcolor:'#16213e', plot_bgcolor:'#16213e',
  font:{{color:'#e0e0e0', family:'system-ui'}},
  margin:{{t:40, b:80, l:50, r:20}}, height:350,
  legend:{{font:{{size:10}}, orientation:'h', y:1.1}},
}};
Plotly.newPlot('top10-{medium_label}', t10_{medium_label}_data, t10_{medium_label}_layout, {{responsive:true}});
"""
    return top10_stacked_js("manga") + top10_stacked_js("anime") + niche_compare_js()


def niche_compare_js():
    pairs_list, anime_only_list, manga_only_list = classify_entries()
    manga_keys = get_entries_by_medium("manga")
    anime_keys = get_entries_by_medium("anime")

    def slug_from_key(k):
        return k.rsplit("_", 1)[0]

    mainstream_manga = [k for k in manga_keys if slug_from_key(k) in MAINSTREAM_SLUGS]
    niche_manga = [k for k in manga_keys if slug_from_key(k) not in MAINSTREAM_SLUGS]
    mainstream_anime = [k for k in anime_keys if slug_from_key(k) in MAINSTREAM_SLUGS]
    niche_anime = [k for k in anime_keys if slug_from_key(k) not in MAINSTREAM_SLUGS]

    def tag_table_js(label, mainstream_keys, niche_keys):
        main_freq = compute_tag_frequencies(all_results, mainstream_keys)
        niche_freq = compute_tag_frequencies(all_results, niche_keys)
        all_tags = set(list(main_freq.keys()) + list(niche_freq.keys()))
        diff = []
        for t in all_tags:
            m = main_freq.get(t, 0)
            n = niche_freq.get(t, 0)
            if m > 0 or n > 0:
                diff.append((t, m, n, m - n))
        diff.sort(key=lambda x: abs(x[3]), reverse=True)
        top_diff = diff[:30]

        main_top = main_freq.most_common(15)
        niche_top = niche_freq.most_common(15)

        return f"""
var {label}_mainTop = {json.dumps(main_top)};
var {label}_nicheTop = {json.dumps(niche_top)};
var {label}_diff = {json.dumps(top_diff)};

var {label}_html = '<div class=\"grid-2\">';
{label}_html += '<div><h3>Mainstream Top Tags</h3><div class=\"tag-list\">';
for (var i = 0; i < {label}_mainTop.length; i++) {{
  {label}_html += '<div class=\"tag-item\"><span>' + {label}_mainTop[i][0] + '</span><span class=\"count\">' + {label}_mainTop[i][1] + '</span></div>';
}}
{label}_html += '</div></div>';

{label}_html += '<div><h3>Niche Top Tags</h3><div class=\"tag-list\">';
for (var i = 0; i < {label}_nicheTop.length; i++) {{
  {label}_html += '<div class=\"tag-item\"><span>' + {label}_nicheTop[i][0] + '</span><span class=\"count\">' + {label}_nicheTop[i][1] + '</span></div>';
}}
{label}_html += '</div></div></div>';

{label}_html += '<div style=\"margin-top:0.75rem\"><h3>Biggest Differences (Mainstream − Niche)</h3><div class=\"tag-list\" style=\"max-height:250px;overflow-y:auto\">';
for (var i = 0; i < {label}_diff.length; i++) {{
  var d = {label}_diff[i];
  var cls = d[3] > 0 ? 'ok' : 'fail';
  {label}_html += '<div class=\"tag-item\"><span>' + d[0] + '</span><span class=\"count ' + cls + '\">' + (d[3] > 0 ? '+' : '') + d[3] + '</span></div>';
}}
{label}_html += '</div></div>';

document.getElementById('niche-compare').innerHTML += '<div style=\"margin-bottom:1rem\"><h3 style=\"color:#e94560\">' + '{label}' + '</h3>' + {label}_html + '</div>';
"""

    result = ""
    result += tag_table_js("Manga", mainstream_manga, niche_manga)
    result += tag_table_js("Anime", mainstream_anime, niche_anime)
    return result


# ── Section 5: Kitsu Field Coverage ─────────────────────────────────────

def section5():
    return """
<div class="card">
  <h2>5. Kitsu Field Coverage</h2>
  <p class="subtitle">Manga vs Anime Kitsu field population rates. Validates Kitsu deepening quality per medium.</p>
  <div class="chart-row">
    <div id="kitsu-manga" class="chart chart-wide"></div>
    <div id="kitsu-anime" class="chart chart-wide"></div>
  </div>
</div>
"""


def section5_js():
    manga_entries = [e for e in SEED_ENTRIES if e.medium == "manga"]
    anime_entries = [e for e in SEED_ENTRIES if e.medium == "anime"]
    mu_counts, mu_total = compute_kitsu_coverage_for(manga_entries)
    au_counts, au_total = compute_kitsu_coverage_for(anime_entries)

    def kitsu_bar_js(div_id, counts, total, label):
        fields = KITSU_FIELDS
        pcts = [counts[f] / total * 100 if total else 0 for f in fields]
        display_names = [f.replace("mediaRelationships", "Relations").replace("favoritesCount", "Favorites")
                         .replace("userCount", "Users").replace("youtubeVideoId", "YouTube")
                         .replace("ageRatingGuide", "Age Rating").replace("abbreviatedTitles", "Alt Titles")
                         .replace("coverImage", "Cover") for f in fields]
        raw_counts = [counts[f] for f in fields]
        colors = ['#4caf50' if p >= 50 else '#f5c518' if p >= 20 else '#e94560' for p in pcts]
        return f"""
var {div_id}_fields = {json.dumps(display_names)};
var {div_id}_pcts = {json.dumps(pcts)};
var {div_id}_colors = {json.dumps(colors)};
var {div_id}_counts = {json.dumps(raw_counts)};
var {div_id}_data = [{{
  orientation:'h', type:'bar',
  y: {div_id}_fields, x: {div_id}_pcts,
  marker:{{color: {div_id}_colors}},
  text: {div_id}_counts.map(function(c,i){{return c+'/'+{total}+' ('+{div_id}_pcts[i].toFixed(0)+'%)'}}),
  textposition:'outside', textfont:{{size:9}},
}}];
var {div_id}_layout = {{
  title:'{label} Kitsu Coverage ({total} entries)',
  xaxis:{{title:'% coverage', range:[0,110]}},
  yaxis:{{tickfont:{{size:9}}}},
  paper_bgcolor:'#16213e', plot_bgcolor:'#16213e',
  font:{{color:'#e0e0e0', family:'system-ui'}},
  margin:{{t:40, b:40, l:100, r:100}}, height:400,
}};
Plotly.newPlot('{div_id}', {div_id}_data, {div_id}_layout, {{responsive:true}});
"""
    return kitsu_bar_js("kitsu-manga", mu_counts, mu_total, "Manga") + \
           kitsu_bar_js("kitsu-anime", au_counts, au_total, "Anime")


# ── Section 6: Anime Adaptations Deep Dive ──────────────────────────────

def section6():
    return """
<div class="card">
  <h2>6. Anime Adaptations Deep Dive</h2>
  <p class="subtitle">Quality deltas for all 17 adaptation pairs, plus tag profile comparison between anime-only originals and adapted anime, and manga-only vs adapted manga.</p>
  <div id="adaptation-deltas" class="chart"></div>
  <div id="berserk-callout"></div>
  <div id="delta-table" style="margin-top:0.5rem"></div>
  <hr class="section-divider">
  <h3>Anime Originals vs Adapted Anime</h3>
  <p class="subtitle">Comparing tag profiles of 4 anime-original entries vs 17 that adapted manga sources.</p>
  <div id="anime-type-compare"></div>
  <hr class="section-divider">
  <h3>Manga-only vs Adapted Manga</h3>
  <p class="subtitle">Comparing 5 manga-only entries vs 17 that received anime adaptations.</p>
  <div id="manga-type-compare"></div>
</div>
"""


def section6_js():
    pairs = build_adaptation_pairs()
    _, anime_only_slugs, manga_only_slugs = classify_entries()

    # Quality deltas
    score_rows = []
    for slug, media_map in sorted(pairs.items()):
        anime_key = f"{slug}_anime"
        manga_key = f"{slug}_manga"
        a_score = get_anilist_score(all_results.get(anime_key, {}))
        m_score = get_anilist_score(all_results.get(manga_key, {}))
        if a_score is not None and m_score is not None:
            delta = a_score - m_score
        else:
            delta = None
        score_rows.append((slug, a_score, m_score, delta))

    slug_order = ["tokyo-ghoul", "promised-neverland", "berserk"]
    slugs = []
    anime_scores = []
    manga_scores = []
    deltas = {}
    for s in slug_order:
        if s in pairs:
            slugs.append(s)
            a = get_anilist_score(all_results.get(f"{s}_anime", {}))
            m = get_anilist_score(all_results.get(f"{s}_manga", {}))
            anime_scores.append(a or 0)
            manga_scores.append(m or 0)
            if a is not None and m is not None:
                deltas[s] = a - m
    for s in sorted(pairs.keys()):
        if s not in slug_order:
            slugs.append(s)
            a = get_anilist_score(all_results.get(f"{s}_anime", {}))
            m = get_anilist_score(all_results.get(f"{s}_manga", {}))
            anime_scores.append(a or 0)
            manga_scores.append(m or 0)
            if a is not None and m is not None:
                deltas[s] = a - m

    annotations_js = []
    for idx, s in enumerate(slugs):
        if s in deltas:
            d = deltas[s]
            color = "'#e94560'" if d < 0 else "'#4caf50'"
            y_pos = max(anime_scores[idx], manga_scores[idx]) + 6
            annotations_js.append(
                f"{{x: '{s}', y: {y_pos}, text: 'Δ = {d:+d}', showarrow: true, "
                f"arrowhead: 1, ax: -40, ay: -40, "
                f"font: {{color: {color}, size: 12, weight: 'bold'}}}}"
            )
    annotations_str = ",\n    ".join(annotations_js)

    # Berserk callout
    berserk_a = get_anilist_score(all_results.get("berserk_anime", {}))
    berserk_m = get_anilist_score(all_results.get("berserk_manga", {}))
    berserk_delta = (berserk_a - berserk_m) if (berserk_a is not None and berserk_m is not None) else None

    # Anime type comparison
    adapted_anime_keys = [f"{s}_anime" for s in pairs.keys()]
    anime_only_keys = [f"{s}_anime" for s in anime_only_slugs]

    def type_compare_js(label, group_a_keys, group_b_keys, group_a_name, group_b_name):
        a_freq = compute_tag_frequencies(all_results, group_a_keys)
        b_freq = compute_tag_frequencies(all_results, group_b_keys)
        all_tags = set(list(a_freq.keys()) + list(b_freq.keys()))
        diff = []
        for t in all_tags:
            ca = a_freq.get(t, 0)
            cb = b_freq.get(t, 0)
            if ca > 0 or cb > 0:
                diff.append((t, ca, cb))
        diff.sort(key=lambda x: abs(x[1] - x[2]), reverse=True)
        top_diff = diff[:20]
        a_top = a_freq.most_common(10)
        b_top = b_freq.most_common(10)

        return f"""
var tc_{label}_a = {json.dumps(a_top)};
var tc_{label}_b = {json.dumps(b_top)};
var tc_{label}_diff = {json.dumps(top_diff)};

var tc_{label}_html = '<div class=\"grid-3\">';
tc_{label}_html += '<div><h3>{group_a_name} Top Tags</h3><div class=\"tag-list\">';
for (var i = 0; i < tc_{label}_a.length; i++) {{
  tc_{label}_html += '<div class=\"tag-item\"><span>' + tc_{label}_a[i][0] + '</span><span class=\"count\">' + tc_{label}_a[i][1] + '</span></div>';
}}
tc_{label}_html += '</div></div>';

tc_{label}_html += '<div><h3>{group_b_name} Top Tags</h3><div class=\"tag-list\">';
for (var i = 0; i < tc_{label}_b.length; i++) {{
  tc_{label}_html += '<div class=\"tag-item\"><span>' + tc_{label}_b[i][0] + '</span><span class=\"count\">' + tc_{label}_b[i][1] + '</span></div>';
}}
tc_{label}_html += '</div></div>';

tc_{label}_html += '<div><h3>Biggest Differences</h3><div class=\"tag-list\">';
for (var i = 0; i < tc_{label}_diff.length; i++) {{
  var d = tc_{label}_diff[i];
  var diffVal = d[1] - d[2];
  var cls = diffVal > 0 ? 'ok' : 'fail';
  tc_{label}_html += '<div class=\"tag-item\"><span>' + d[0] + '</span><span class=\"count ' + cls + '\">' + (diffVal > 0 ? '+' : '') + diffVal + '</span></div>';
}}
tc_{label}_html += '</div></div></div>';

document.getElementById('{label}').innerHTML = tc_{label}_html;
"""

    delta_table = '<table style="margin-top:0.5rem"><thead><tr><th>Pair</th><th>Anime Score</th><th>Manga Score</th><th>Delta</th></tr></thead><tbody>'
    for slug, a, m, d in score_rows:
        delta_str = f"{d:+d}" if d is not None else "—"
        cls = "fail" if d is not None and d < 0 else "ok"
        delta_table += f'<tr><td>{slug}</td><td>{a or "—"}</td><td>{m or "—"}</td><td class="{cls}">{delta_str}</td></tr>'
    delta_table += '</tbody></table>'

    return f"""
var slugs = {json.dumps(slugs)};
var animeScores = {json.dumps(anime_scores)};
var mangaScores = {json.dumps(manga_scores)};
var data = [{{
  type:'bar', name:'Anime', x:slugs, y:animeScores,
  marker:{{color:'#e94560'}},
  text:animeScores, textposition:'outside', textfont:{{size:9}},
}}, {{
  type:'bar', name:'Manga', x:slugs, y:mangaScores,
  marker:{{color:'#f5c518'}},
  text:mangaScores, textposition:'outside', textfont:{{size:9}},
}}];
var layout = {{
  title:'AniList Scores: Anime vs Manga (17 adaptation pairs)',
  xaxis:{{tickangle:-30, tickfont:{{size:9}}}},
  yaxis:{{title:'Score (0-100)', range:[0,115]}},
  barmode:'group',
  paper_bgcolor:'#16213e', plot_bgcolor:'#16213e',
  font:{{color:'#e0e0e0', family:'system-ui'}},
  margin:{{t:50, b:80, l:50, r:20}},
  annotations:[{annotations_str}],
  legend:{{font:{{size:10}}, orientation:'h', y:1.1}},
}};
Plotly.newPlot('adaptation-deltas', data, layout, {{responsive:true}});

document.getElementById('berserk-callout').innerHTML = '<div class="annotation" style="border-left-color:#e94560;font-size:1rem;margin-top:1rem">' +
  '<strong>Berserk Quality Delta: {berserk_delta if berserk_delta is not None else "—"}</strong><br>' +
  'Manga: <strong>{berserk_m}</strong> &nbsp;|&nbsp; Anime (2016): <strong>{berserk_a}</strong><br>' +
  'The most divergent adaptation in the seed set ({abs(berserk_delta) if berserk_delta else "?"} points). ' +
  'Validates quality delta for identifying failed adaptations.</div>';

{type_compare_js("anime-type-compare", anime_only_keys, adapted_anime_keys, "Anime Originals (4)", "Adapted Anime (17)")}
{type_compare_js("manga-type-compare", [f"{s}_manga" for s in manga_only_slugs], [f"{s}_manga" for s in pairs.keys()], "Manga-only (5)", "Adapted Manga (17)")}

document.getElementById('delta-table').innerHTML = '{delta_table}';
"""


# ── Section 7: Demographic Consistency ──────────────────────────────────

def section7():
    return """
<div class="card">
  <h2>7. Demographic Consistency</h2>
  <p class="subtitle">Demographic labels from AniList tags, MAL genres, and MU categories across sources.</p>
  <div id="demo-content"></div>
</div>
"""


def section7_js():
    demo_rows = []
    for entry in SEED_ENTRIES:
        key = f"{entry.slug}_{entry.medium}"
        parsed = all_results.get(key, {})
        demos = get_demographic_sources(parsed)
        if demos:
            demo_rows.append((key, demos))

    agreement_rows = []
    for key, demos in demo_rows:
        vals = list(demos.values())
        if len(set(vals)) == 1 and len(vals) > 1:
            status = "&#10003; Agree"
        elif len(vals) > 1:
            status = "&#10007; Conflict"
        else:
            status = "— Single source"
        agreement_rows.append((display_key(key), demos, status))

    table = '<table><thead><tr><th>Entry</th><th>AniList</th><th>MAL</th><th>MU</th><th>Status</th></tr></thead><tbody>'
    for name, demos, status in agreement_rows:
        al = escape_html(demos.get("anilist", "—"))
        mal = escape_html(demos.get("mal", "—"))
        mu = escape_html(demos.get("mangaupdates", "—"))
        cls = "ok" if "Agree" in status else ("fail" if "Conflict" in status else "")
        table += f'<tr><td>{name}</td><td>{al}</td><td>{mal}</td><td>{mu}</td><td class="{cls}">{status}</td></tr>'
    table += '</tbody></table>'

    conflicts = [r for r in agreement_rows if "Conflict" in r[2]]
    conflicts_html = ""
    if conflicts:
        conflicts_html = '<div class="annotation"><strong>Conflicting demographics:</strong><ul>'
        for name, demos, _ in conflicts:
            parts = " vs ".join(f"{k}={v}" for k, v in demos.items())
            conflicts_html += f"<li>{name}: {parts}</li>"
        conflicts_html += "</ul></div>"

    return f"""
document.getElementById('demo-content').innerHTML = `
  {conflicts_html}
  <div style="max-height:400px;overflow-y:auto">{table}</div>
`;
"""


# ── Section 8: MU User Recommendations ──────────────────────────────────

def section8():
    return """
<div class="card">
  <h2>8. MangaUpdates User Recommendations</h2>
  <p class="subtitle">Number of MU user recommendations per entry (manga only).</p>
  <div id="mu-recs" class="chart"></div>
</div>
"""


def section8_js():
    mu_rec_counts = []
    for entry in SEED_ENTRIES:
        if entry.medium == "manga":
            key = f"{entry.slug}_{entry.medium}"
            count = get_mu_user_recs(entry.slug)
            mu_rec_counts.append((key, count))

    items = sorted(mu_rec_counts, key=lambda x: x[1])
    labels = [display_key(k) for k, _ in items]
    counts = [c for _, c in items]

    return f"""
var muLabels = {json.dumps(labels)};
var muCounts = {json.dumps(counts)};
var muColors = muCounts.map(function(c){{return c > 5 ? '#4caf50' : c > 0 ? '#f5c518' : '#e94560'}});
var muData = [{{
  type:'bar', x:muLabels, y:muCounts,
  marker:{{color:muColors}},
  text:muCounts, textposition:'outside', textfont:{{size:9}},
}}];
var muLayout = {{
  title:'MU User Recommendations per Entry',
  xaxis:{{tickangle:-45, tickfont:{{size:8}}}},
  yaxis:{{title:'Number of User Recs'}},
  paper_bgcolor:'#16213e', plot_bgcolor:'#16213e',
  font:{{color:'#e0e0e0', family:'system-ui'}},
  margin:{{t:50, b:120, l:50, r:20}},
}};
Plotly.newPlot('mu-recs', muData, muLayout, {{responsive:true}});
"""


# ── JS Data Embed ────────────────────────────────────────────────────────

def build_js_data():
    tag_lookup = build_tag_lookup(all_results)
    name_to_key_js = json.dumps(NAME_TO_KEY)
    tag_data_js = json.dumps(tag_lookup)

    # Build source→entries mapping for pie drill-down
    entries_by_source = {s: [] for s in SOURCES}
    for key in sorted(all_results.keys()):
        parsed = all_results[key]
        for src in SOURCES:
            if isinstance(parsed.get(src), dict):
                entries_by_source[src].append(display_key(key))

    return f"""
var NAME_TO_KEY = {name_to_key_js};
var TAG_DATA = {tag_data_js};
"""


# ── Word Cloud ───────────────────────────────────────────────────────────

def wordcloud_js():
    return """
function showWordCloud(entryKey, source) {
  var container = document.getElementById('wordcloud-container');
  var labelEl = document.getElementById('wordcloud-label');
  var tagsEl = document.getElementById('wordcloud-tags');

  var tagKey = entryKey + '_' + source;
  var tags = TAG_DATA[tagKey];
  if (!tags || tags.length === 0) {
    container.style.display = 'none';
    return;
  }

  var displayName = entryKey.replace(/_/g, ' ').replace(/(\\b\\w)/g, function(c){return c.toUpperCase();});
  labelEl.textContent = source + ' tags for ' + displayName + ' (' + tags.length + ' total)';
  container.style.display = 'block';

  // Sort by score descending (rank for AL/MU, fixed for Kitsu)
  var sorted = tags.map(function(t) {
    var name = t.name || t.category || '?';
    var score = t.rank || t.votes || 50;
    var cssClass = 'wc-tag ';
    if (source === 'anilist') cssClass += 'wc-tag-al';
    else if (source === 'mangaupdates') cssClass += 'wc-tag-mu';
    else cssClass += 'wc-tag-kt';
    var color;
    if (score >= 70) color = '#4caf50';
    else if (score >= 40) color = '#f5c518';
    else color = '#e94560';
    var fontSize = 0.7 + (score / 100) * 1.8;
    return {name: name, score: score, cssClass: cssClass, color: color, fontSize: fontSize};
  }).sort(function(a, b) { return b.score - a.score; });

  tagsEl.innerHTML = sorted.map(function(t) {
    return '<span class="' + t.cssClass + '" style="font-size:' + t.fontSize + 'rem;color:' + t.color + ';" title="score: ' + t.score + '">' + t.name + '</span>';
  }).join('');
}
"""


# ── Main ──────────────────────────────────────────────────────────────────

all_results = {}


def main():
    global all_results
    print("Parsing all 43 seed entries...")
    all_results = parse_all()
    print(f"  Parsed {len(all_results)} entries")

    # Rec overlap stats
    rec_rows = compute_rec_overlaps(all_results)
    mean_j = sum(r[5] for r in rec_rows) / len(rec_rows) * 100
    n_with_both = sum(1 for r in rec_rows if r[3] and r[4])
    print(f"  Mean Jaccard: {mean_j:.1f}%  |  Both AniList+MAL recs: {n_with_both}")

    # Generate HTML
    print("Generating HTML...")
    html = build_html()

    OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT_PATH.write_text(html, encoding="utf-8")
    size = len(html)
    print(f"\nReport written to: {OUTPUT_PATH}")
    print(f"File size: {size:,} bytes ({size/1024:.1f} KB)")


if __name__ == "__main__":
    main()
