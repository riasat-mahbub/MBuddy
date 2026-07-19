#!/usr/bin/env python3
"""
Deep cross-source field value comparison for Phase 0.
Loads all raw JSON from 6 sources, computes agreement metrics, emits markdown report.
"""

import json
import os
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple, Set
from collections import defaultdict
from dataclasses import dataclass, field
import re

# ─── Config ──────────────────────────────────────────────────────────────
DISCOVERY_DIR = Path("data/discovery")
SOURCES = ["anilist", "kitsu", "mal", "jikan", "mangaupdates", "manami"]
SEED_SLUGS = [
    "frieren", "solo-leveling", "one-piece", "vinland-saga", "berserk",
    "monster", "fullmetal-alchemist", "attack-on-titan", "made-in-abyss", "death-note"
]
MEDIUMS = ["anime", "manga"]

# Source display names
SRC_NAME = {
    "anilist": "AniList", "kitsu": "Kitsu", "mal": "MAL API v2",
    "jikan": "Jikan", "mangaupdates": "MangaUpdates", "manami": "manami"
}

# ─── Helpers ──────────────────────────────────────────────────────────────

def load_json(path: Path) -> Optional[Dict]:
    if not path.exists():
        return None
    try:
        with open(path, 'r', encoding='utf-8') as f:
            return json.load(f)
    except Exception as e:
        print(f"  ✗ Failed to load {path}: {e}")
        return None

def slug_for(slug: str, medium: str, source: str) -> str:
    """File slug varies by source"""
    if source in ("anilist", "kitsu", "mal"):
        return f"{slug}_{medium}"
    elif source == "jikan":
        return slug
    elif source == "mangaupdates":
        return slug
    return slug

def get_nested(d: Dict, *keys, default=None) -> Any:
    """Safe nested dict access"""
    for k in keys:
        if isinstance(d, dict) and k in d:
            d = d[k]
        else:
            return default
    return d

def normalize_str(s: Any) -> str:
    """Normalize string for comparison"""
    if s is None:
        return ""
    if isinstance(s, list):
        s = " ".join(str(x) for x in s)
    return re.sub(r'\s+', ' ', str(s)).strip().lower()

def compare_values(a: Any, b: Any) -> str:
    """Return agreement level: EXACT, MINOR_DIFF, SEMANTIC_DIFF, CONFLICT, MISSING"""
    if a is None and b is None:
        return "MISSING"
    if a is None or b is None:
        return "MISSING"
    
    na, nb = normalize_str(a), normalize_str(b)
    if na == nb:
        return "EXACT"
    
    # Check for semantic equivalence (e.g., status enums)
    if na in ("finished", "complete", "completed") and nb in ("finished", "complete", "completed"):
        return "SEMANTIC_DIFF"
    if na in ("releasing", "ongoing", "current", "currently publishing", "currently airing") and \
       nb in ("releasing", "ongoing", "current", "currently publishing", "currently airing"):
        return "SEMANTIC_DIFF"
    
    # Minor: case/whitespace/punctuation
    if re.sub(r'[^\w]', '', na) == re.sub(r'[^\w]', '', nb):
        return "MINOR_DIFF"
    
    return "CONFLICT"

# ─── Field Extractors per Source ──────────────────────────────────────────

def extract_anilist(raw: Dict, medium: str) -> Dict:
    """Extract normalized fields from AniList raw JSON"""
    d = {}
    d["id"] = str(raw.get("id"))
    d["mal_id"] = str(raw.get("idMal")) if raw.get("idMal") else None
    d["titles"] = {
        "en": raw.get("title", {}).get("english"),
        "ja": raw.get("title", {}).get("native"),
        "romaji": raw.get("title", {}).get("romaji"),
    }
    d["synopsis"] = raw.get("description")
    d["status"] = raw.get("status")
    d["type"] = raw.get("type")
    d["format"] = raw.get("format")
    d["genres"] = raw.get("genres") or []
    d["tags"] = [{"name": t["name"], "rank": t.get("rank"), "spoiler": t.get("isMediaSpoiler")} 
                 for t in (raw.get("tags") or [])]
    d["score"] = raw.get("averageScore")
    d["mean_score"] = raw.get("meanScore")
    d["popularity"] = raw.get("popularity")
    d["favourites"] = raw.get("favourites")
    d["country"] = raw.get("countryOfOrigin")
    d["is_adult"] = raw.get("isAdult")
    d["start_date"] = f"{raw.get('startDate', {}).get('year')}-{raw.get('startDate', {}).get('month'):02d}" if raw.get('startDate', {}).get('year') else None
    d["end_date"] = f"{raw.get('endDate', {}).get('year')}-{raw.get('endDate', {}).get('month'):02d}" if raw.get('endDate', {}).get('year') else None
    d["image"] = raw.get("coverImage", {}).get("large")
    d["banner"] = raw.get("bannerImage")
    
    if medium == "manga":
        d["chapters"] = raw.get("chapters")
        d["volumes"] = raw.get("volumes")
    else:
        d["episodes"] = raw.get("episodes")
        d["duration"] = raw.get("duration")
        d["season"] = raw.get("season")
        d["season_year"] = raw.get("seasonYear")
        d["source"] = raw.get("source")
        d["studios"] = [s["name"] for s in (raw.get("studios", {}).get("nodes") or []) if s.get("name")]
    
    # Staff
    staff = []
    for edge in (raw.get("staff", {}).get("edges") or []):
        node = edge.get("node", {})
        name = node.get("name", {}).get("full")
        if name:
            staff.append({"name": name, "role": edge.get("role"), "id": str(node.get("id")) if node.get("id") else None})
    d["staff"] = staff
    
    # Characters
    chars = []
    for edge in (raw.get("characters", {}).get("edges") or []):
        node = edge.get("node", {})
        name = node.get("name", {}).get("full")
        if name:
            chars.append({"name": name, "role": edge.get("role"), "description": node.get("description"), "id": str(node.get("id")) if node.get("id") else None})
    d["characters"] = chars
    
    # Relations
    rels = []
    for edge in (raw.get("relations", {}).get("edges") or []):
        node = edge.get("node", {})
        rels.append({"type": edge.get("relationType"), "target_id": str(node.get("id")), "target_title": node.get("title", {}).get("romaji"), "target_type": node.get("type", "").lower()})
    d["relations"] = rels
    
    # External IDs
    ext = {"anilist": str(raw.get("id"))}
    if raw.get("idMal"):
        ext["mal"] = str(raw.get("idMal"))
    for link in (raw.get("externalLinks") or []):
        site = (link.get("site") or "").lower().replace(" ", "")
        if site == "mangaupdates":
            ext["mangaupdates"] = str(link.get("id") or "")
        elif site == "anidb":
            ext["anidb"] = str(link.get("id") or "")
        elif site == "kitsu":
            ext["kitsu"] = str(link.get("id") or "")
    d["external_ids"] = ext
    
    return d


def extract_kitsu(raw: Dict, medium: str) -> Dict:
    """Extract normalized fields from Kitsu raw JSON"""
    d = {}
    attrs = raw.get("attributes", {})
    d["id"] = str(raw.get("id"))
    d["titles"] = {
        "en": attrs.get("titles", {}).get("en") or attrs.get("titles", {}).get("en_us"),
        "ja": attrs.get("titles", {}).get("ja_jp"),
        "romaji": attrs.get("titles", {}).get("en_jp") or attrs.get("titles", {}).get("en_us"),
    }
    d["synopsis"] = attrs.get("synopsis") or attrs.get("description")
    d["status"] = attrs.get("status")
    d["subtype"] = attrs.get("subtype")
    d["genres"] = []  # Kitsu uses categories, not genres
    d["score"] = float(attrs.get("averageRating")) if attrs.get("averageRating") and attrs.get("averageRating") != "null" else None
    d["rating_frequencies"] = attrs.get("ratingFrequencies")
    d["user_count"] = attrs.get("userCount")
    d["favorites"] = attrs.get("favoritesCount")
    d["popularity_rank"] = attrs.get("popularityRank")
    d["rating_rank"] = attrs.get("ratingRank")
    d["age_rating"] = attrs.get("ageRating")
    d["age_rating_guide"] = attrs.get("ageRatingGuide")
    d["start_date"] = attrs.get("startDate")[:7] if attrs.get("startDate") else None
    d["end_date"] = attrs.get("endDate")[:7] if attrs.get("endDate") else None
    d["image"] = attrs.get("posterImage", {}).get("large") or attrs.get("posterImage", {}).get("original")
    d["cover_image"] = attrs.get("coverImage", {}).get("large") or attrs.get("coverImage", {}).get("original")
    
    if medium == "manga":
        d["chapters"] = attrs.get("chapterCount")
        d["volumes"] = attrs.get("volumeCount")
    else:
        d["episodes"] = attrs.get("episodeCount")
        d["duration"] = attrs.get("episodeLength")
        d["season"] = attrs.get("season")
    
    d["external_ids"] = {"kitsu": str(raw.get("id"))}
    return d


def extract_mal(raw: Dict, medium: str) -> Dict:
    """Extract normalized fields from MAL API v2 raw JSON"""
    d = {}
    d["id"] = str(raw.get("id"))
    d["titles"] = {
        "en": raw.get("alternative_titles", {}).get("en"),
        "ja": raw.get("alternative_titles", {}).get("ja"),
        "romaji": raw.get("title"),
    }
    d["synopsis"] = raw.get("synopsis")
    d["status"] = raw.get("status")
    d["media_type"] = raw.get("media_type")
    d["genres"] = [g["name"] for g in (raw.get("genres") or []) if g.get("name")]
    d["score"] = raw.get("mean")
    d["rank"] = raw.get("rank")
    d["popularity"] = raw.get("popularity")
    d["num_list_users"] = raw.get("num_list_users")
    d["num_scoring_users"] = raw.get("num_scoring_users")
    d["nsfw"] = raw.get("nsfw")
    d["start_date"] = raw.get("start_date")[:7] if raw.get("start_date") else None
    d["end_date"] = raw.get("end_date")[:7] if raw.get("end_date") else None
    d["image"] = raw.get("main_picture", {}).get("large")
    d["pictures"] = [p.get("medium") for p in (raw.get("pictures") or []) if p.get("medium")]
    d["background"] = raw.get("background")
    
    if medium == "manga":
        d["chapters"] = raw.get("num_chapters")
        d["volumes"] = raw.get("num_volumes")
        # Authors with roles
        authors = []
        for a in (raw.get("authors") or []):
            node = a.get("node", {})
            first = node.get("first_name", "")
            last = node.get("last_name", "")
            name = f"{first} {last}".strip()
            if name:
                authors.append({"name": name, "role": a.get("role"), "id": str(node.get("id")) if node.get("id") else None})
        d["authors"] = authors
        d["serialization"] = raw.get("serialization", [{}])[0].get("name") if raw.get("serialization") else None
    else:
        d["episodes"] = raw.get("num_episodes")
        d["duration"] = raw.get("average_episode_duration")
        d["start_season"] = raw.get("start_season", {}).get("season")
        d["start_season_year"] = raw.get("start_season", {}).get("year")
        d["broadcast"] = raw.get("broadcast")
        d["source"] = raw.get("source")
        d["rating"] = raw.get("rating")
        # Studios
        d["studios"] = [s["name"] for s in (raw.get("studios") or []) if s.get("name")]
        # Related
        rels = []
        for rel in (raw.get("related_anime") or []):
            rels.append({"type": rel.get("relation_type"), "target_id": str(rel.get("node", {}).get("id")), "target_title": rel.get("node", {}).get("title")})
        d["relations"] = rels
    
    d["external_ids"] = {"mal": str(raw.get("id"))}
    return d


def extract_jikan(raw: Dict, medium: str) -> Dict:
    """Extract normalized fields from Jikan raw JSON"""
    d = {}
    d["id"] = str(raw.get("mal_id"))
    d["titles"] = {
        "en": raw.get("title_english"),
        "ja": raw.get("title_japanese"),
        "romaji": raw.get("title"),
        "synonyms": raw.get("title_synonyms") or [],
    }
    d["synopsis"] = raw.get("synopsis")
    d["status"] = raw.get("status")
    d["type"] = raw.get("type")
    d["genres"] = [g["name"] for g in (raw.get("genres") or []) if g.get("name")]
    d["explicit_genres"] = [g["name"] for g in (raw.get("explicit_genres") or []) if g.get("name")]
    d["themes"] = [t["name"] for t in (raw.get("themes") or []) if t.get("name")]
    d["demographics"] = [d["name"] for d in (raw.get("demographics") or []) if d.get("name")]
    d["score"] = raw.get("score")
    d["scored_by"] = raw.get("scored_by")
    d["rank"] = raw.get("rank")
    d["popularity"] = raw.get("popularity")
    d["members"] = raw.get("members")
    d["favorites"] = raw.get("favorites")
    d["start_date"] = raw.get("start_date")[:7] if raw.get("start_date") else None
    d["end_date"] = raw.get("end_date")[:7] if raw.get("end_date") else None
    d["image"] = (raw.get("images", {}).get("jpg", {}).get("large_image_url"))
    d["trailer"] = raw.get("trailer", {}).get("youtube_id") if raw.get("trailer") else None
    d["streaming"] = [(s["name"], s["url"]) for s in (raw.get("streaming") or []) if s.get("name") and s.get("url")]
    d["broadcast"] = raw.get("broadcast")
    d["source"] = raw.get("source")
    d["rating"] = raw.get("rating")
    d["duration"] = raw.get("duration")
    
    if medium == "manga":
        d["chapters"] = raw.get("chapters")
        d["volumes"] = raw.get("volumes")
        d["authors"] = [{"name": a.get("name"), "role": a.get("role")} for a in (raw.get("authors") or []) if a.get("name")]
        d["serialization"] = [s["name"] for s in (raw.get("serialization") or []) if s.get("name")]
    else:
        d["episodes"] = raw.get("episodes")
        d["aired"] = raw.get("aired")
        d["season"] = raw.get("season")
        d["year"] = raw.get("year")
        d["studios"] = [s["name"] for s in (raw.get("studios") or []) if s.get("name")]
        d["producers"] = [p["name"] for p in (raw.get("producers") or []) if p.get("name")]
        d["licensors"] = [l["name"] for l in (raw.get("licensors") or []) if l.get("name")]
    
    # Relations
    rels = []
    for r in (raw.get("relations") or []):
        for entry in r.get("entry") or []:
            rels.append({"type": r.get("relation"), "target_id": str(entry.get("mal_id")), "target_title": entry.get("name"), "target_type": entry.get("type")})
    d["relations"] = rels
    
    # External IDs
    ext = {"mal": str(raw.get("mal_id"))}
    for ex in (raw.get("external") or []):
        name = (ex.get("name") or "").lower()
        url = ex.get("url") or ""
        if "anilist" in name:
            ext["anilist"] = ex.get("external_id") or url.rsplit("/", 1)[-1]
        elif "anidb" in name:
            ext["anidb"] = ex.get("external_id") or url.rsplit("/", 1)[-1]
        elif "kitsu" in name:
            ext["kitsu"] = ex.get("external_id") or url.rsplit("/", 1)[-1]
    d["external_ids"] = ext
    
    return d


def extract_mangaupdates(raw: Dict) -> Dict:
    """Extract normalized fields from MangaUpdates raw JSON"""
    d = {}
    d["id"] = str(raw.get("series_id") or raw.get("id"))
    d["titles"] = {
        "en": raw.get("title"),
        "ja": None,
        "romaji": raw.get("title"),
    }
    d["synopsis"] = raw.get("description")
    d["status"] = raw.get("status", {}).get("name") if isinstance(raw.get("status"), dict) else raw.get("status")
    d["type"] = raw.get("type")
    d["year"] = raw.get("year")
    d["bayesian_rating"] = raw.get("bayesian_rating")
    d["rating_votes"] = raw.get("rating_votes")
    d["genres"] = [g["genre"] for g in (raw.get("genres") or []) if isinstance(g, dict) and g.get("genre")]
    d["categories"] = [{"name": c.get("category"), "votes": c.get("vote"), "score": c.get("score")} 
                       for c in (raw.get("categories") or []) if isinstance(c, dict) and c.get("category")]
    d["latest_chapter"] = raw.get("latest_chapter")
    d["image"] = ((raw.get("image") or {}).get("url") or {}).get("original")
    d["licensed"] = raw.get("licensed")
    d["completed"] = raw.get("completed")
    
    # Authors with roles
    authors = []
    for a in (raw.get("authors") or []):
        if isinstance(a, dict) and a.get("name"):
            authors.append({"name": a["name"].strip(), "role": a.get("role", "Author")})
    d["authors"] = authors
    
    d["external_ids"] = {"mangaupdates": str(raw.get("series_id") or raw.get("id") or "")}
    return d


def extract_manami(raw: Dict, mal_id: int) -> Optional[Dict]:
    """Extract from manami by MAL ID"""
    if not raw or "data" not in raw:
        return None
    for entry in raw["data"]:
        sources = entry.get("sources", [])
        for src in sources:
            if "myanimelist.net/anime/" in src and str(mal_id) in src:
                d = {}
                d["id"] = str(entry.get("id"))
                d["title"] = entry.get("title")
                d["synonyms"] = entry.get("synonyms", [])
                d["status"] = entry.get("status")
                d["type"] = entry.get("type")
                d["episodes"] = entry.get("episodes")
                d["score"] = entry.get("score", {}).get("statisticalMode") if entry.get("score") else None
                d["picture"] = entry.get("picture")
                d["sources"] = sources
                return d
    return None


# ─── Main Comparison Logic ────────────────────────────────────────────────

def load_all_data() -> Dict:
    """Load all raw JSON files for all seed entries and sources"""
    data = {}
    
    for slug in SEED_SLUGS:
        data[slug] = {}
        for medium in MEDIUMS:
            data[slug][medium] = {}
            
            # AniList
            path = DISCOVERY_DIR / "anilist" / f"{slug}_{medium}.json"
            if path.exists():
                raw = load_json(path)
                if raw:
                    data[slug][medium]["anilist"] = extract_anilist(raw, medium)
            
            # Kitsu
            path = DISCOVERY_DIR / "kitsu" / f"{slug}_{medium}.json"
            if path.exists():
                raw = load_json(path)
                if raw:
                    data[slug][medium]["kitsu"] = extract_kitsu(raw, medium)
            
            # MAL API v2
            path = DISCOVERY_DIR / "mal" / f"{slug}_{medium}.json"
            if path.exists():
                raw = load_json(path)
                if raw:
                    data[slug][medium]["mal"] = extract_mal(raw, medium)
            
            # Jikan
            path = DISCOVERY_DIR / "jikan" / f"{slug}.json"
            if path.exists():
                raw = load_json(path)
                if raw:
                    # Jikan API returns data directly at root level (no "data" wrapper in saved files)
                    jikan_data = raw
                    # Check if this entry matches the medium we want
                    jikan_type = jikan_data.get("type", "")
                    if (medium == "anime" and jikan_type in ["TV", "Movie", "OVA", "Special", "ONA", "Music"]) or \
                       (medium == "manga" and jikan_type in ["Manga", "Manhwa", "Manhua", "Light Novel", "Doujinshi"]):
                        data[slug][medium]["jikan"] = extract_jikan(jikan_data, medium)
            
            # MangaUpdates (manga only)
            if medium == "manga":
                path = DISCOVERY_DIR / "mangaupdates" / f"{slug}.json"
                if path.exists():
                    raw = load_json(path)
                    if raw:
                        data[slug][medium]["mangaupdates"] = extract_mangaupdates(raw)
            
            # manami (anime only, lookup by MAL ID)
            if medium == "anime":
                anilist_data = data[slug][medium].get("anilist")
                mal_id = anilist_data.get("mal_id") if anilist_data else None
                if mal_id:
                    manami_path = DISCOVERY_DIR / "manami" / "anime-offline-database.json"
                    if manami_path.exists():
                        raw = load_json(manami_path)
                        if raw:
                            manami_data = extract_manami(raw, int(mal_id))
                            if manami_data:
                                data[slug][medium]["manami"] = manami_data
    
    return data


def compare_field(values: Dict[str, Any]) -> Dict:
    """Compare a field across sources"""
    sources_with_val = {k: v for k, v in values.items() if v is not None and v != "" and v != [] and v != {}}
    
    if len(sources_with_val) < 2:
        return {
            "coverage": len(sources_with_val),
            "agreement": "N/A",
            "details": {}
        }
    
    # Pairwise comparison
    srcs = list(sources_with_val.keys())
    agreements = []
    for i in range(len(srcs)):
        for j in range(i+1, len(srcs)):
            a, b = sources_with_val[srcs[i]], sources_with_val[srcs[j]]
            agreements.append(compare_values(a, b))
    
    # Overall agreement
    if all(a == "EXACT" for a in agreements):
        overall = "EXACT"
    elif all(a in ("EXACT", "MINOR_DIFF") for a in agreements):
        overall = "MINOR_DIFF"
    elif all(a in ("EXACT", "MINOR_DIFF", "SEMANTIC_DIFF") for a in agreements):
        overall = "SEMANTIC_DIFF"
    else:
        overall = "CONFLICT"
    
    return {
        "coverage": len(sources_with_val),
        "agreement": overall,
        "pairwise": dict(zip([f"{srcs[i]}-{srcs[j]}" for i in range(len(srcs)) for j in range(i+1, len(srcs))], agreements)),
        "values": {k: str(v)[:200] for k, v in sources_with_val.items()}
    }


def analyze_entry(slug: str, medium: str, entry_data: Dict) -> Dict:
    """Analyze all fields for one entry/medium"""
    results = {}
    
    # Define field groups and their extractors
    field_groups = {
        "identity": ["id", "titles", "synopsis", "status", "type", "start_date", "end_date", "image"],
        "scoring": ["score", "popularity", "rank", "favourites", "user_count", "scored_by", "num_list_users", "num_scoring_users"],
        "classification": ["genres", "tags", "categories", "themes", "demographics", "explicit_genres", "subtype", "age_rating", "country", "is_adult", "nsfw"],
        "media_specific": ["chapters", "volumes", "episodes", "duration", "season", "season_year", "source", "studios", "broadcast", "rating", "serialization", "latest_chapter", "bayesian_rating"],
        "people": ["staff", "authors", "characters"],
        "relations": ["relations", "recommendations"],
        "external_ids": ["external_ids"],
    }
    
    for group_name, fields in field_groups.items():
        group_results = {}
        for field_name in fields:
            # Collect values from each source
            values = {}
            for src_name, src_data in entry_data.items():
                if field_name in src_data:
                    values[src_name] = src_data[field_name]
            
            if values:
                group_results[field_name] = compare_field(values)
        
        if group_results:
            results[group_name] = group_results
    
    return results


def compute_source_stats(all_results: Dict) -> Dict:
    """Compute aggregate stats per source"""
    stats = defaultdict(lambda: {"fields_present": 0, "fields_compared": 0, "exact": 0, "minor": 0, "semantic": 0, "conflict": 0})
    
    for slug in all_results:
        for medium in all_results[slug]:
            for group in all_results[slug][medium]:
                for field_name, comp in all_results[slug][medium][group].items():
                    for src in comp.get("values", {}):
                        stats[src]["fields_present"] += 1
                    if comp["coverage"] >= 2:
                        for src in comp.get("values", {}):
                            stats[src]["fields_compared"] += 1
                        if comp["agreement"] == "EXACT":
                            for src in comp.get("values", {}):
                                stats[src]["exact"] += 1
                        elif comp["agreement"] == "MINOR_DIFF":
                            for src in comp.get("values", {}):
                                stats[src]["minor"] += 1
                        elif comp["agreement"] == "SEMANTIC_DIFF":
                            for src in comp.get("values", {}):
                                stats[src]["semantic"] += 1
                        elif comp["agreement"] == "CONFLICT":
                            for src in comp.get("values", {}):
                                stats[src]["conflict"] += 1
    
    return dict(stats)


def unique_fields_analysis(all_results: Dict) -> Dict:
    """Find fields unique to each source"""
    field_sources = defaultdict(set)
    
    for slug in all_results:
        for medium in all_results[slug]:
            for group in all_results[slug][medium]:
                for field_name in all_results[slug][medium][group]:
                    for src in all_results[slug][medium][group][field_name].get("values", {}):
                        field_sources[field_name].add(src)
    
    unique = defaultdict(list)
    for field, srcs in field_sources.items():
        if len(srcs) == 1:
            unique[list(srcs)[0]].append(field)
    
    return dict(unique)


def generate_report(all_results: Dict, stats: Dict, unique: Dict) -> str:
    """Generate the markdown report"""
    lines = []
    
    lines.append("# Deep Cross-Source Field Value Comparison")
    lines.append("")
    lines.append(f"Generated: {__import__('datetime').datetime.now().isoformat()}")
    lines.append(f"Entries: {len(SEED_SLUGS)} × 2 mediums = {len(SEED_SLUGS)*2} comparisons")
    lines.append(f"Sources: {', '.join(SRC_NAME.values())}")
    lines.append("")
    
    # Source stats
    lines.append("## 1. Source Aggregate Statistics")
    lines.append("")
    lines.append("| Source | Fields Present | Fields Compared | EXACT | MINOR_DIFF | SEMANTIC_DIFF | CONFLICT |")
    lines.append("|--------|----------------|-----------------|-------|------------|---------------|----------|")
    for src in ["anilist", "kitsu", "mal", "jikan", "mangaupdates", "manami"]:
        s = stats.get(src, {})
        lines.append(f"| {SRC_NAME[src]} | {s.get('fields_present',0)} | {s.get('fields_compared',0)} | {s.get('exact',0)} | {s.get('minor',0)} | {s.get('semantic',0)} | {s.get('conflict',0)} |")
    lines.append("")
    
    # Unique fields
    lines.append("## 2. Unique Field Contributions")
    lines.append("")
    lines.append("Fields found in ONLY ONE source (high-value unique contributions):")
    lines.append("")
    for src in ["anilist", "kitsu", "mal", "jikan", "mangaupdates", "manami"]:
        fields = unique.get(src, [])
        if fields:
            lines.append(f"### {SRC_NAME[src]} ({len(fields)} unique fields)")
            lines.append("")
            for f in sorted(fields):
                lines.append(f"- `{f}`")
            lines.append("")
    
    # Per-entry deep dives
    lines.append("## 3. Per-Entry Deep Dives")
    lines.append("")
    lines.append("For each of the 20 mediums, field-by-field comparison across all available sources.")
    lines.append("")
    
    for slug in SEED_SLUGS:
        for medium in MEDIUMS:
            if slug not in all_results or medium not in all_results[slug]:
                continue
            
            lines.append(f"### {slug.replace('-', ' ').title()} ({medium})")
            lines.append("")
            
            entry_res = all_results[slug][medium]
            available_sources = set()
            for group in entry_res.values():
                for comp in group.values():
                    available_sources.update(comp.get("values", {}).keys())
            
            lines.append(f"**Available sources**: {', '.join(SRC_NAME[s] for s in sorted(available_sources))}")
            lines.append("")
            
            for group_name, group_data in entry_res.items():
                lines.append(f"#### {group_name.replace('_', ' ').title()}")
                lines.append("")
                lines.append("| Field | Coverage | Agreement | Pairwise Details | Values |")
                lines.append("|-------|----------|-----------|------------------|--------|")
                
                for field_name, comp in sorted(group_data.items()):
                    coverage = comp["coverage"]
                    agreement = comp["agreement"]
                    pairwise = ", ".join(f"{k}:{v}" for k, v in comp.get("pairwise", {}).items())
                    values = "; ".join(f"{k}={v[:80]}" for k, v in comp.get("values", {}).items())
                    lines.append(f"| {field_name} | {coverage} | {agreement} | {pairwise} | {values} |")
                
                lines.append("")
    
    return "\n".join(lines)


def main():
    print("Loading all data...")
    all_data = load_all_data()
    
    print("Analyzing...")
    all_results = {}
    for slug in SEED_SLUGS:
        all_results[slug] = {}
        for medium in MEDIUMS:
            if slug in all_data and medium in all_data[slug]:
                all_results[slug][medium] = analyze_entry(slug, medium, all_data[slug][medium])
    
    print("Computing stats...")
    stats = compute_source_stats(all_results)
    unique = unique_fields_analysis(all_results)
    
    print("Generating report...")
    report = generate_report(all_results, stats, unique)
    
    output_path = Path("/tmp/deep-comparison-v2.md")
    output_path.write_text(report, encoding='utf-8')
    print(f"Report written to {output_path}")
    
    # Also save raw analysis as JSON for potential reuse
    json_path = Path("/tmp/deep-comparison-v2.json")
    json_path.write_text(json.dumps({
        "results": all_results,
        "stats": stats,
        "unique": unique
    }, indent=2, default=str), encoding='utf-8')
    print(f"JSON data written to {json_path}")


if __name__ == "__main__":
    main()