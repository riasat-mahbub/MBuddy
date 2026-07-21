#!/usr/bin/env python3
"""
Generate interactive HTML report comparing MBuddy data sources.
"""

import json
import os
from pathlib import Path
from collections import defaultdict

BASE = Path("/home/riasat/Projects/MBuddy/data/discovery")

SEED_ENTRIES = [
    ("frieren", "anime", 154587, 52991),
    ("frieren", "manga", 118586, 126287),
    ("vinland-saga", "anime", 101348, 37521),
    ("vinland-saga", "manga", 30642, 642),
    ("berserk", "anime", 21560, 32379),
    ("berserk", "manga", 30002, 2),
    ("one-piece", "anime", 21, 21),
    ("one-piece", "manga", 30013, 13),
    ("solo-leveling", "anime", 151807, 52299),
    ("solo-leveling", "manga", 105398, 121496),
    ("monster", "anime", 19, 19),
    ("monster", "manga", 30001, 1),
    ("fullmetal-alchemist", "anime", 5114, 5114),
    ("fullmetal-alchemist", "manga", 30025, 25),
    ("attack-on-titan", "anime", 16498, 16498),
    ("attack-on-titan", "manga", 53390, 23390),
    ("made-in-abyss", "anime", 97986, 34599),
    ("made-in-abyss", "manga", 86551, 91941),
    ("death-note", "anime", 1535, 1535),
    ("death-note", "manga", 30021, 21),
]

def load_json(path):
    try:
        with open(path) as f:
            return json.load(f)
    except Exception as e:
        print(f"Error loading {path}: {e}")
        return None

def extract_anilist(data, medium):
    if not data:
        return {}
    if medium == "anime":
        episodes = data.get("episodes")
        duration = data.get("duration")
        season = data.get("season")
        season_year = data.get("seasonYear")
    else:
        episodes = data.get("chapters")
        duration = None
        season = None
        season_year = None
    
    staff_count = 0
    if "staff" in data and "edges" in data["staff"]:
        staff_count = len(data["staff"]["edges"])
    
    char_count = 0
    if "characters" in data and "edges" in data["characters"]:
        char_count = len(data["characters"]["edges"])
    
    tags = data.get("tags", [])
    genres = data.get("genres", [])
    
    return {
        "score": data.get("averageScore"),
        "score_scale": "0-100",
        "status": data.get("status"),
        "genres": genres,
        "episodes_chapters": episodes,
        "duration": duration,
        "volumes": data.get("volumes") if medium == "manga" else None,
        "season": season,
        "season_year": season_year,
        "format": data.get("format"),
        "source": data.get("source"),
        "staff_count": staff_count,
        "char_count": char_count,
        "tags": [t["name"] for t in tags],
        "tag_ranks": {t["name"]: t["rank"] for t in tags},
        "favourites": data.get("favourites"),
        "popularity": data.get("popularity"),
        "cover_color": data.get("coverImage", {}).get("color"),
        "relations": data.get("relations", {}).get("edges", []),
    }

def extract_mal(data, medium):
    if not data:
        return {}
    
    if medium == "anime":
        eps = data.get("num_episodes")
        dur = data.get("average_episode_duration")
        broadcast = data.get("broadcast")
        rating = data.get("rating")
    else:
        eps = data.get("num_chapters")
        dur = None
        broadcast = None
        rating = None
    
    genres = [g["name"] for g in data.get("genres", [])]
    demographics = [d["name"] for d in data.get("demographics", [])] if "demographics" in data else []
    
    return {
        "score": data.get("mean"),
        "score_scale": "0-10",
        "status": data.get("status"),
        "genres": genres,
        "demographics": demographics,
        "episodes_chapters": eps,
        "duration": dur,
        "volumes": data.get("num_volumes") if medium == "manga" else None,
        "start_date": data.get("start_date"),
        "end_date": data.get("end_date"),
        "media_type": data.get("media_type"),
        "rating": rating,
        "broadcast": broadcast,
        "rank": data.get("rank"),
        "popularity": data.get("popularity"),
        "num_list_users": data.get("num_list_users"),
        "num_scoring_users": data.get("num_scoring_users"),
        "nsfw": data.get("nsfw"),
        "background": data.get("background"),
        "recommendations": data.get("recommendations", []),
        "related_anime": data.get("related_anime", []),
    }

def extract_kitsu(data, medium):
    if not data:
        return {}
    attr = data.get("attributes", {})
    
    return {
        "score": float(attr.get("averageRating", 0)) if attr.get("averageRating") else None,
        "score_scale": "0-100",
        "status": attr.get("status"),
        "genres": [],
        "episodes_chapters": attr.get("episodeCount") if medium == "anime" else attr.get("chapterCount"),
        "duration": attr.get("episodeLength") if medium == "anime" else None,
        "volumes": attr.get("volumeCount") if medium == "manga" else None,
        "start_date": attr.get("startDate"),
        "end_date": attr.get("endDate"),
        "subtype": attr.get("subtype"),
        "age_rating": attr.get("ageRating"),
        "age_rating_guide": attr.get("ageRatingGuide"),
        "slug": attr.get("slug"),
        "youtube_video_id": attr.get("youtubeVideoId"),
        "user_count": attr.get("userCount"),
        "favorites_count": attr.get("favoritesCount"),
        "popularity_rank": attr.get("popularityRank"),
        "rating_rank": attr.get("ratingRank"),
        "total_length": attr.get("totalLength"),
        "next_release": attr.get("nextRelease"),
        "titles": attr.get("titles", {}),
        "canonical_title": attr.get("canonicalTitle"),
    }

def extract_mangaupdates(data):
    if not data:
        return {}
    
    categories = data.get("categories", [])
    cat_names = [c["category"] for c in categories] if categories else []
    cat_votes = {c["category"]: c.get("votes", 0) for c in categories}
    
    return {
        "score": data.get("bayesian_rating"),
        "score_scale": "0-10",
        "genres": data.get("genres", []),
        "categories": cat_names,
        "category_votes": cat_votes,
        "latest_chapter": data.get("latest_chapter"),
        "status": data.get("status"),
        "completed": data.get("completed"),
        "year": data.get("year"),
        "type": data.get("type"),
        "authors": data.get("authors", []),
        "publishers": data.get("publishers", []),
        "publications": data.get("publications", []),
        "related_series": data.get("related_series", []),
        "rating_votes": data.get("rating_votes"),
        "rank": data.get("rank", {}),
        "lists": data.get("rank", {}).get("lists", {}),
        "associated_titles": data.get("associated", []),
    }

def scan_all_files():
    """Scan all data files and extract structured data."""
    data = {
        "entries": {},
        "sources": {
            "anilist": {"anime": 0, "manga": 0, "fields": set()},
            "mal": {"anime": 0, "manga": 0, "fields": set()},
            "kitsu": {"anime": 0, "manga": 0, "fields": set()},
            "mangaupdates": {"anime": 0, "manga": 0, "fields": set()},
        }
    }
    
    for slug, medium, anilist_id, mal_id in SEED_ENTRIES:
        key = f"{slug}_{medium}"
        data["entries"][key] = {
            "slug": slug,
            "medium": medium,
            "anilist_id": anilist_id,
            "mal_id": mal_id,
            "anilist": {},
            "mal": {},
            "kitsu": {},
            "mangaupdates": {},
        }
        
        # AniList
        path = BASE / "anilist" / f"{slug}_{medium}.json"
        if path.exists():
            raw = load_json(path)
            extracted = extract_anilist(raw, medium)
            data["entries"][key]["anilist"] = extracted
            data["sources"]["anilist"][medium] += 1
            data["sources"]["anilist"]["fields"].update(extracted.keys())
        
        # MAL
        path = BASE / "mal" / f"{slug}_{medium}.json"
        if path.exists():
            raw = load_json(path)
            extracted = extract_mal(raw, medium)
            data["entries"][key]["mal"] = extracted
            data["sources"]["mal"][medium] += 1
            data["sources"]["mal"]["fields"].update(extracted.keys())
        
        # Kitsu
        path = BASE / "kitsu" / f"{slug}_{medium}.json"
        if path.exists():
            raw = load_json(path)
            extracted = extract_kitsu(raw, medium)
            data["entries"][key]["kitsu"] = extracted
            data["sources"]["kitsu"][medium] += 1
            data["sources"]["kitsu"]["fields"].update(extracted.keys())
        
        # MangaUpdates (manga only, uses different slug for AoT)
        if medium == "manga":
            mu_slug = slug
            if slug == "attack-on-titan":
                mu_slug = "shingeki-no-kyojin"
            path = BASE / "mangaupdates" / f"{mu_slug}.json"
            if path.exists():
                raw = load_json(path)
                extracted = extract_mangaupdates(raw)
                data["entries"][key]["mangaupdates"] = extracted
                data["sources"]["mangaupdates"]["manga"] += 1
                data["sources"]["mangaupdates"]["fields"].update(extracted.keys())
    
    for src in data["sources"]:
        data["sources"][src]["fields"] = list(data["sources"][src]["fields"])
    
    return data

def write_report(data, output_path):
    """Write the HTML report with embedded data."""
    
    data_json = json.dumps(data, indent=2)
    
    html_template = '''<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>MBuddy Data Source Comparison Report</title>
    <script src="https://cdn.plot.ly/plotly-2.30.0.min.js"></script>
    <style>
        * { box-sizing: border-box; margin: 0; padding: 0; }
        body { font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif; line-height: 1.6; background: #f8f9fa; color: #212529; }
        .container { max-width: 1400px; margin: 0 auto; padding: 20px; }
        header { background: #fff; padding: 30px; border-radius: 8px; margin-bottom: 20px; box-shadow: 0 2px 4px rgba(0,0,0,0.1); }
        h1 { font-size: 2rem; color: #1a1a2e; margin-bottom: 10px; }
        .subtitle { color: #6c757d; font-size: 1.1rem; }
        .section { background: #fff; padding: 25px; border-radius: 8px; margin-bottom: 20px; box-shadow: 0 2px 4px rgba(0,0,0,0.1); }
        h2 { font-size: 1.5rem; color: #1a1a2e; margin-bottom: 20px; padding-bottom: 10px; border-bottom: 2px solid #e9ecef; }
        h3 { font-size: 1.2rem; color: #343a40; margin: 20px 0 10px; }
        .grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(300px, 1fr)); gap: 20px; }
        .card { background: #f8f9fa; padding: 20px; border-radius: 6px; border-left: 4px solid #4361ee; }
        .card h4 { color: #4361ee; margin-bottom: 10px; }
        .metric { display: inline-block; background: #e9ecef; padding: 8px 16px; border-radius: 20px; margin: 4px; font-size: 0.9rem; }
        .metric strong { color: #4361ee; }
        table { width: 100%; border-collapse: collapse; margin: 15px 0; font-size: 0.9rem; }
        th, td { padding: 10px; text-align: left; border-bottom: 1px solid #e9ecef; }
        th { background: #f8f9fa; font-weight: 600; color: #495057; }
        tr:hover { background: #f8f9fa; }
        .chart { width: 100%; height: 450px; margin: 20px 0; }
        .badge { display: inline-block; padding: 4px 10px; border-radius: 4px; font-size: 0.75rem; font-weight: 600; margin: 2px; }
        .badge-anime { background: #e3f2fd; color: #1976d2; }
        .badge-manga { background: #f3e5f5; color: #7b1fa2; }
        .tab-buttons { display: flex; gap: 10px; margin-bottom: 20px; }
        .tab-btn { padding: 10px 20px; background: #e9ecef; border: none; border-radius: 6px; cursor: pointer; font-weight: 500; }
        .tab-btn.active { background: #4361ee; color: white; }
        .tab-content { display: none; }
        .tab-content.active { display: block; }
        .status-tag { font-family: monospace; font-size: 0.8rem; padding: 2px 8px; border-radius: 4px; background: #e9ecef; }
        .note { background: #fff3e0; padding: 15px; border-radius: 6px; border-left: 4px solid #ff9800; margin: 15px 0; font-size: 0.9rem; }
        .note-title { font-weight: 600; color: #e65100; margin-bottom: 5px; }
        .comparison-table th:nth-child(1) { width: 180px; }
    </style>
</head>
<body>
    <div class="container">
        <header>
            <h1>MBuddy Data Source Comparison Report</h1>
            <p class="subtitle">Comprehensive analysis of 6 data sources across 10 anime/manga entries</p>
        </header>
        
        <section class="section">
            <h2>Executive Summary</h2>
            <div class="grid">
                <div class="card">
                    <h4>Dataset Overview</h4>
                    <p><strong>10 entries</strong> \u00d7 2 mediums = 20 canonical entries</p>
                    <p>Sources: AniList, MAL API v2, Kitsu, MangaUpdates, Jikan (anime-only, 5/10), manami (bulk anime index)</p>
                </div>
                <div class="card">
                    <h4>Coverage by Source</h4>
                    <div id="coverage-summary"></div>
                </div>
                <div class="card">
                    <h4>Key Finding</h4>
                    <p>AniList is the most comprehensive single source (embedded staff, characters, scored tags). MAL provides unique viewership stats. Kitsu is link-based (rich data behind relationships). MangaUpdates is manga-only with community categories.</p>
                </div>
            </div>
        </section>
        
        <section class="section">
            <h2>Source Profiles</h2>
            <div class="grid" id="source-cards"></div>
        </section>
        
        <section class="section">
            <h2>Field Coverage Matrix</h2>
            <div class="tab-buttons">
                <button class="tab-btn active" onclick="showTab(\'anime-coverage\')">Anime Fields</button>
                <button class="tab-btn" onclick="showTab(\'manga-coverage\')">Manga Fields</button>
            </div>
            <div id="anime-coverage" class="tab-content active">
                <div id="coverage-heatmap-anime" class="chart"></div>
            </div>
            <div id="manga-coverage" class="tab-content">
                <div id="coverage-heatmap-manga" class="chart"></div>
            </div>
        </section>
        
        <section class="section">
            <h2>Score Comparison (Normalized to 0-100)</h2>
            <div class="tab-buttons">
                <button class="tab-btn active" onclick="showTab(\'anime-scores\')">Anime</button>
                <button class="tab-btn" onclick="showTab(\'manga-scores\')">Manga</button>
            </div>
            <div id="anime-scores" class="tab-content active">
                <div id="score-chart-anime" class="chart"></div>
            </div>
            <div id="manga-scores" class="tab-content">
                <div id="score-chart-manga" class="chart"></div>
            </div>
            <div class="note">
                <div class="note-title">Note:</div>
                Scores normalized: AniList/Kitsu (0-100) unchanged, MAL/Jikan/MangaUpdates (0-10) \u00d710. 
                Kitsu scores are systematically 3-5 points lower than AniList/MAL.
            </div>
        </section>
        
        <section class="section">
            <h2>Status Terminology Mapping</h2>
            <p>Same canonical state expressed differently across sources:</p>
            <div id="status-table"></div>
        </section>
        
        <section class="section">
            <h2>Genre Coverage & Agreement</h2>
            <div class="tab-buttons">
                <button class="tab-btn active" onclick="showTab(\'anime-genres\')">Anime</button>
                <button class="tab-btn" onclick="showTab(\'manga-genres\')">Manga</button>
            </div>
            <div id="anime-genres" class="tab-content active">
                <div id="genre-chart-anime" class="chart"></div>
            </div>
            <div id="manga-genres" class="tab-content">
                <div id="genre-chart-manga" class="chart"></div>
            </div>
        </section>
        
        <section class="section">
            <h2>Unique Fields by Source</h2>
            <div class="grid" id="unique-fields"></div>
        </section>
        
        <section class="section">
            <h2>Data Quality Issues & Anomalies</h2>
            <div id="quality-issues"></div>
        </section>
        
        <section class="section">
            <h2>Ingestion Pipeline Recommendations</h2>
            <div class="grid" id="recommendations"></div>
        </section>
    </div>

    <script>
        const REPORT_DATA = ''' + data_json + ''';
        
        function showTab(tabId) {
            document.querySelectorAll(".tab-content").forEach(el => el.classList.remove("active"));
            document.querySelectorAll(".tab-btn").forEach(el => el.classList.remove("active"));
            document.getElementById(tabId).classList.add("active");
            event.target.classList.add("active");
        }
        
        function renderCoverageSummary() {
            const sources = REPORT_DATA.sources;
            const html = Object.entries(sources).map(([src, info]) => {
                const total = info.anime + info.manga;
                return "<span class=\"metric\"><strong>" + src + "</strong>: " + total + " files (" + info.anime + " anime, " + info.manga + " manga)</span>";
            }).join("");
            document.getElementById("coverage-summary").innerHTML = html;
        }
        
        function renderSourceCards() {
            const sources = [
                {id: "anilist", name: "AniList", medium: "both", type: "GraphQL", auth: "None", rate: "90 req/min", color: "#00A8E8"},
                {id: "mal", name: "MAL API v2", medium: "both", type: "REST", auth: "Client ID", rate: "30-60 req/min", color: "#2E51A2"},
                {id: "kitsu", name: "Kitsu", medium: "both", type: "JSON:API", auth: "None", rate: "60 req/min", color: "#FF6B6B"},
                {id: "mangaupdates", name: "MangaUpdates", medium: "manga", type: "REST", auth: "None", rate: "15 req/min", color: "#4CAF50"},
                {id: "jikan", name: "Jikan v4", medium: "anime", type: "REST", auth: "None", rate: "30 req/min", color: "#FF9800"},
                {id: "manami", name: "manami-project", medium: "anime", type: "Static JSON", auth: "None", rate: "One-time", color: "#9C27B0"},
            ];
            
            const html = sources.map(s => {
                const info = REPORT_DATA.sources[s.id] || {anime: 0, manga: 0, fields: []};
                const badgeClass = s.medium === "both" ? "badge-anime" : (s.medium === "anime" ? "badge-anime" : "badge-manga");
                const fieldsList = info.fields.slice(0, 8).join(", ") + (info.fields.length > 8 ? "..." : "");
                return "<div class=\"card\"><h4 style=\"color: " + s.color + ";\">" + s.name + "</h4>" +
                    "<span class=\"badge " + badgeClass + "\">" + s.medium + "</span>" +
                    "<div style=\"margin: 10px 0;\"><span class=\"metric\">Type: " + s.type + "</span>" +
                    "<span class=\"metric\">Auth: " + s.auth + "</span>" +
                    "<span class=\"metric\">Rate: " + s.rate + "</span></div>" +
                    "<div>Files: " + info.anime + " anime, " + info.manga + " manga</div>" +
                    "<div style=\"margin-top: 10px; font-size: 0.85rem; color: #6c757d;\">Key fields: " + fieldsList + "</div></div>";
            }).join("");
            document.getElementById("source-cards").innerHTML = html;
        }
        
        function renderCoverageHeatmap() {
            const animeFields = [
                "score", "status", "genres", "episodes_chapters", "duration", "season", "season_year",
                "format", "source", "staff_count", "char_count", "tags", "favourites", "popularity",
                "broadcast", "rating", "rank", "num_list_users", "streaming", "themes", "trailer"
            ];
            const mangaFields = [
                "score", "status", "genres", "episodes_chapters", "volumes", "authors", "publishers",
                "serialization", "categories", "latest_chapter", "bayesian_rating", "rating_votes"
            ];
            
            const sourceFieldMap = {};
            for (const [key, entry] of Object.entries(REPORT_DATA.entries)) {
                for (const src of ["anilist", "mal", "kitsu", "mangaupdates"]) {
                    if (!sourceFieldMap[src]) sourceFieldMap[src] = new Set();
                    const edata = entry[src];
                    if (edata) Object.keys(edata).forEach(k => sourceFieldMap[src].add(k));
                }
            }
            
            const animeMatrix = animeFields.map(field => ({
                field: field,
                anilist: sourceFieldMap.anilist?.has(field) || false,
                mal: sourceFieldMap.mal?.has(field) || false,
                kitsu: sourceFieldMap.kitsu?.has(field) || false,
                mangaupdates: sourceFieldMap.mangaupdates?.has(field) || false,
            }));
            
            const mangaMatrix = mangaFields.map(field => ({
                field: field,
                anilist: sourceFieldMap.anilist?.has(field) || false,
                mal: sourceFieldMap.mal?.has(field) || false,
                kitsu: sourceFieldMap.kitsu?.has(field) || false,
                mangaupdates: sourceFieldMap.mangaupdates?.has(field) || false,
            }));
            
            renderHeatmap("coverage-heatmap-anime", animeMatrix, "Anime Field Coverage");
            renderHeatmap("coverage-heatmap-manga", mangaMatrix, "Manga Field Coverage");
        }
        
        function renderHeatmap(divId, matrix, title) {
            const sources = ["anilist", "mal", "kitsu", "mangaupdates"];
            const sourceLabels = ["AniList", "MAL API", "Kitsu", "MangaUpdates"];
            
            const z = matrix.map(row => sources.map(s => row[s] ? 1 : 0));
            const text = matrix.map(row => sources.map(s => row[s] ? "\u2713" : "\u2717"));
            
            const trace = {
                z: z,
                x: sourceLabels,
                y: matrix.map(r => r.field),
                type: "heatmap",
                colorscale: [[0, "#ffebee"], [1, "#4361ee"]],
                showscale: false,
                text: text,
                texttemplate: "%{text}",
                textfont: {size: 14},
                hoverongaps: false,
            };
            
            const layout = {
                title: title,
                xaxis: {side: "top"},
                yaxis: {autorange: "reversed"},
                margin: {l: 180, r: 20, t: 50, b: 20},
                height: Math.max(400, matrix.length * 28),
            };
            
            Plotly.newPlot(divId, [trace], layout, {displayModeBar: false});
        }
        
        function renderScoreCharts() {
            const entries = Object.values(REPORT_DATA.entries);
            
            const animeData = entries.filter(e => e.medium === "anime");
            const mangaData = entries.filter(e => e.medium === "manga");
            
            renderScoreChart("score-chart-anime", animeData, "Anime Scores by Source (0-100)");
            renderScoreChart("score-chart-manga", mangaData, "Manga Scores by Source (0-100)");
        }
        
        function renderScoreChart(divId, entries, title) {
            const sources = ["anilist", "mal", "kitsu", "mangaupdates"];
            const sourceLabels = ["AniList", "MAL API", "Kitsu", "MangaUpdates"];
            const colors = ["#00A8E8", "#2E51A2", "#FF6B6B", "#4CAF50"];
            
            const traces = [];
            sources.forEach((src, idx) => {
                const scores = [];
                const labels = [];
                entries.forEach(e => {
                    const val = e[src]?.score;
                    const scale = e[src]?.score_scale;
                    if (val !== undefined && val !== null) {
                        let norm = val;
                        if (scale === "0-10") norm = val * 10;
                        scores.push(norm);
                        labels.push(e.slug);
                    }
                });
                if (scores.length > 0) {
                    traces.push({
                        x: labels,
                        y: scores,
                        name: sourceLabels[idx],
                        type: "scatter",
                        mode: "lines+markers",
                        line: {color: colors[idx], width: 2},
                        marker: {size: 8, color: colors[idx]},
                    });
                }
            });
            
            const layout = {
                title: title,
                xaxis: {title: "Entry", tickangle: -45},
                yaxis: {title: "Normalized Score (0-100)", range: [0, 105]},
                hovermode: "x unified",
                legend: {orientation: "h", y: -0.2},
                margin: {b: 100},
                height: 450,
            };
            
            Plotly.newPlot(divId, traces, layout, {displayModeBar: false});
        }
        
        function renderStatusTable() {
            const entries = Object.values(REPORT_DATA.entries);
            const statusMap = {};
            
            entries.forEach(e => {
                if (e.medium === "anime") {
                    const sources = ["anilist", "mal", "kitsu"];
                    sources.forEach(src => {
                        const val = e[src]?.status;
                        if (val) {
                            if (!statusMap[val]) statusMap[val] = {anilist: 0, mal: 0, kitsu: 0};
                            statusMap[val][src]++;
                        }
                    });
                }
            });
            
            let html = "<table class=\"comparison-table\"><thead><tr><th>Raw Status Value</th><th>AniList Count</th><th>MAL Count</th><th>Kitsu Count</th><th>Canonical</th></tr></thead><tbody>";
            for (const [raw, counts] of Object.entries(statusMap)) {
                let canonical = raw.toLowerCase().replace(/ /g, "_");
                if (["releasing", "currently_airing", "currently_publishing", "current"].includes(canonical)) canonical = "releasing";
                if (["finished", "finished_airing", "complete"].includes(canonical)) canonical = "finished";
                html += "<tr><td><span class=\"status-tag\">" + raw + "</span></td><td>" + (counts.anilist || 0) + "</td><td>" + (counts.mal || 0) + "</td><td>" + (counts.kitsu || 0) + "</td><td><strong>" + canonical + "</strong></td></tr>";
            }
            html += "</tbody></table>";
            document.getElementById("status-table").innerHTML = html;
        }
        
        function renderGenreCharts() {
            const entries = Object.values(REPORT_DATA.entries);
            const animeEntries = entries.filter(e => e.medium === "anime");
            const mangaEntries = entries.filter(e => e.medium === "manga");
            
            renderGenreChart("genre-chart-anime", animeEntries, "Anime");
            renderGenreChart("genre-chart-manga", mangaEntries, "Manga");
        }
        
        function renderGenreChart(divId, entries, label) {
            const sources = ["anilist", "mal", "kitsu", "mangaupdates"];
            const sourceLabels = ["AniList", "MAL", "Kitsu", "MangaUpdates"];
            
            const data = [];
            entries.forEach(e => {
                sources.forEach((src, idx) => {
                    const genres = e[src]?.genres || [];
                    data.push({
                        entry: e.slug,
                        source: sourceLabels[idx],
                        count: genres.length,
                    });
                });
            });
            
            const trace = {
                x: data.map(d => d.entry),
                y: data.map(d => d.count),
                type: "bar",
                name: "Genre Count",
                marker: {color: data.map(d => {
                    if (d.source === "AniList") return "#00A8E8";
                    if (d.source === "MAL") return "#2E51A2";
                    if (d.source === "Kitsu") return "#FF6B6B";
                    return "#4CAF50";
                })},
                text: data.map(d => d.source + ": " + d.count),
                hoverinfo: "text",
            };
            
            const layout = {
                title: label + " Genre Count per Entry by Source",
                barmode: "group",
                xaxis: {tickangle: -45},
                yaxis: {title: "Number of Genres"},
                margin: {b: 100},
                height: 450,
            };
            
            Plotly.newPlot(divId, [trace], layout, {displayModeBar: false});
        }
        
        function renderUniqueFields() {
            const uniqueFields = {
                "AniList": ["tags (scored 0-100)", "staff (embedded with roles)", "characters (embedded with VAs)", "favourites count", "popularity rank", "cover image color palette", "banner image", "relations graph"],
                "MAL API": ["broadcast schedule (day/time)", "viewership stats (watching/completed/dropped)", "recommendations with counts", "related anime/manga graph", "NSFW rating", "background history text"],
                "Kitsu": ["slug (URL-friendly ID)", "YouTube trailer ID", "rating histogram (all user votes)", "multi-language titles (8+ langs)", "next release date", "total length in minutes"],
                "MangaUpdates": ["community categories (voted)", "bayesian rating", "latest chapter number", "anime adaptation chapter mapping", "publisher/serialization details", "author names (Surname Given format)", "associated titles (17+ languages)"],
                "Jikan": ["opening/ending themes with episode ranges", "streaming platform URLs", "external links (AniDB, ANN, Wikipedia)", "producers & licensors", "trailer embed URL"],
                "manami": ["cross-source URL index (aggregator)", "multiple score metrics (mean/geo mean/median)", "duration in seconds", "anime season/year structured"],
            };
            
            const html = Object.entries(uniqueFields).map(([src, fields]) => {
                return "<div class=\"card\"><h4>" + src + "</h4><ul style=\"margin-left: 20px;\">" + fields.map(f => "<li>" + f + "</li>").join("") + "</ul></div>";
            }).join("");
            document.getElementById("unique-fields").innerHTML = html;
        }
        
        function renderQualityIssues() {
            const issues = [
                {title: "Kitsu: Link-based data model", desc: "Genres, staff, characters, streaming links are NOT embedded in the main response — they require separate relationship API calls. Single fetcher call yields minimal data."},
                {title: "Jikan: Partial coverage (5/10 anime)", desc: "Only 5 of 10 anime entries fetched. Missing: Attack on Titan, Berserk, Made in Abyss, Monster, Vinland Saga. Jikan is a MAL wrapper shutting down Oct 2026."},
                {title: "manami: Bare-bones index only", desc: "41k entries but NO synopsis, NO description, NO genres, NO tags. Only titles, IDs, scores, season/year, duration. Useful only as cross-reference index."},
                {title: "MangaUpdates: Slug inconsistency", desc: "Attack on Titan file named \"shingeki-no-kyojin.json\" while others use English slugs. Status is human-readable string (\"34 Volumes (Complete)\", \"15 Volumes (Hiatus)\") requiring regex parsing."},
                {title: "Score scale discrepancies", desc: "Kitsu systematically 3-5 points lower than AniList/MAL (e.g., One Piece: AniList 87, MAL 87.3, Kitsu 84). AniList and MAL agree closely."},
                {title: "Ongoing series: Null vs 0", desc: "AniList uses null for unknown episodes/chapters. MAL uses 0. Both mean \"unknown\" for ongoing series like One Piece, Frieren manga."},
                {title: "Jikan trailer data quality", desc: "youtube_id is null but embed_url exists — contradictory. Themes array sometimes empty."},
                {title: "MAL chapter/volume counts = 0", desc: "For ongoing manga (One Piece, Frieren), MAL reports num_chapters=0, num_volumes=0 instead of current count or null."},
            ];
            
            const html = issues.map(issue => "<div class=\"note\"><div class=\"note-title\">" + issue.title + "</div>" + issue.desc + "</div>").join("");
            document.getElementById("quality-issues").innerHTML = html;
        }
        
        function renderRecommendations() {
            const recs = [
                {title: "Primary Metadata Source", desc: "AniList for both anime & manga. Best coverage: tags, staff, characters, relations, external IDs (idMal)."},
                {title: "Score Normalization", desc: "Store raw score + scale per source. Normalize to 0-100: AniList/Kitsu \u00d71, MAL/Jikan/MU \u00d710. Flag Kitsu outliers (-3 to -5)."},
                {title: "Status Canonicalization", desc: "Map: releasing/current/currently_airing/currently_publishing \u2192 releasing. finished/finished_airing/complete \u2192 finished. hiatus/cancelled/upcoming as-is."},
                {title: "Enrichment Fallback Chain", desc: "Synopsis: AniList > MAL > Kitsu. Genres: AniList > MAL > Kitsu (via relationships). Staff/Chars: AniList only. Themes/Streaming: Jikan (while available). Manga metadata: MU > AniList > MAL."},
                {title: "Entity Resolution", desc: "1. Exact external_id match (conf 1.0). 2. AniList idMal \u2192 MAL (0.95). 3. Kitsu /mappings (0.95). 4. Exact normalized title (0.9). 5. Fuzzy title \u226590 (0.8). 6. BGE-M3 cosine \u22650.92 (0.7). <0.7 \u2192 manual review."},
                {title: "Manga-Specific", desc: "Use MangaUpdates for: chapter counts, anime adaptation mapping, publisher info, bayesian rating, community categories. AniList for tags/staff. MAL for viewership stats."},
            ];
            
            const html = recs.map(r => "<div class=\"card\"><h4>" + r.title + "</h4><p>" + r.desc + "</p></div>").join("");
            document.getElementById("recommendations").innerHTML = html;
        }
        
        // Initialize all
        renderCoverageSummary();
        renderSourceCards();
        renderCoverageHeatmap();
        renderScoreCharts();
        renderStatusTable();
        renderGenreCharts();
        renderUniqueFields();
        renderQualityIssues();
        renderRecommendations();
    </script>
</body>
</html>'''
    
    with open(output_path, 'w') as f:
        f.write(html_template)
    
    print(f"Report written to {output_path}")

if __name__ == "__main__":
    print("Scanning data files...")
    data = scan_all_files()
    
    print("Generating report...")
    output_path = Path("/home/riasat/Projects/MBuddy/report.html")
    write_report(data, output_path)
    
    print("Done!")