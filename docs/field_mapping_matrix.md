# Field Mapping Matrix

Canonical field mapping across AniList, Jikan/MAL, MangaUpdates, and manami-project.

## Legend

| Symbol | Meaning |
|--------|---------|
| ✓ | Available and populated |
| ~ | Available but format differs |
| — | Not available |

## Core Fields

| Canonical Field | AniList | Jikan/MAL | MangaUpdates | manami-project | Notes |
|---|---|---|---|---|---|
| **titles.en** | `title.english` | `title_english` | `title` | — | MU only has English/romaji |
| **titles.ja** | `title.native` | `title_japanese` | — | — | MU doesn't provide Japanese titles |
| **titles.romaji** | `title.romaji` | `title` | `title` | `title` | Consistent across all sources |
| **synopsis** | `description` (HTML) | `synopsis` (HTML) | `description` (HTML) | — | All use HTML. Must strip before embedding |
| **status** | Enum: FINISHED/RELEASING/CANCELLED/HIATUS | Enum: Finished Airing/Currently Airing/Not yet aired/Publishing | Descriptive text: "15 Volumes (Ongoing)" | Enum: FINISHED/ONGOING/UPCOMING | **Need canonical enum + mapping table** |
| **genres** | `genres[]` (strings) | `genres[]` ({name, mal_id}) | `genres[]` ({genre}) | `tags[]` (strings) | AniList most consistent |
| **tags** | `tags[]` ({name, rank 0-100}) | — | `categories[]` ({category, votes}) | `tags[]` (strings only) | **Different structure per source** |
| **score** | `averageScore` (0-100) | `score` (0-10, normalized ×10) | `bayesian_rating` (0-10, ×10) | `score.arithmeticMean` | Normalize all to 0-100 |
| **popularity** | `popularity` (int) | `popularity` (int) | `popularity_rank.month` | — | Simple int comparision |
| **rank** | — | `rank` (int) | — | — | Only Jikan provides this |
| **image_url** | `coverImage.large` | `images.jpg.large_image_url` | `image.url.original` | `picture` | All have it, different paths |
| **adult** | `isAdult` (bool) | `rating` (PG-13/R+) | `hentai` (bool) | — | Different semantics |
| **country** | `countryOfOrigin` (JP/KR/CN) | — | — | — | Only AniList provides this |

## Manga-Specific Fields

| Canonical Field | AniList | Jikan/MAL | MangaUpdates |
|---|---|---|---|
| **chapters** | `chapters` (int) | `chapters` (int) | `latest_chapter` (int) |
| **volumes** | `volumes` (int) | `volumes` (int) | — |
| **demographic** | — | `demographics[]` | `type` (Manga/Manhwa/Manhua) |

## Anime-Specific Fields

| Canonical Field | AniList | Jikan/MAL | manami-project |
|---|---|---|---|
| **episodes** | `episodes` (int) | `episodes` (int) | `episodes` (int) |
| **duration** | `duration` (mins) | `duration` (string, "24 min per ep") | — |
| **season** | `season` (SPRING/SUMMER/FALL/WINTER) | `season` (spring/summer/fall/winter) | `animeSeason.season` |
| **year** | `seasonYear` (int) | `year` (int) | `animeSeason.year` |
| **studios** | `studios.nodes[].name` | `studios[].name` | `studios[]` |
| **source_material** | `source` (MANGA/NOVEL/ORIGINAL/etc.) | `source` (Manga/Novel/Original/etc.) | — |

## Entity Fields

| Canonical Field | AniList | Jikan/MAL | MangaUpdates |
|---|---|---|---|
| **staff[].name** | `staff.edges[].node.name.full` | `staff[].person.name.full` | `authors[].name` |
| **staff[].role** | `staff.edges[].role` (string) | `staff[].positions[]` | `authors[].role` ("Author") |
| **characters[].name** | `characters.edges[].node.name.full` | `characters[].character.name.full` | — |
| **characters[].role** | `characters.edges[].role` (MAIN/SUPPORTING/BACKGROUND) | `characters[].role` (Main/Supporting) | — |

## External ID Mappings

| Provider | How to Extract | Example |
|---|---|---|
| **AniList** | `external_ids.anilist` | `"1535"` |
| **MAL** | `external_ids.mal` (from `idMal` or Jikan response) | `"1535"` |
| **MangaUpdates** | `external_ids.mangaupdates` (from search or AniList externalLinks) | `"3479935384"` |
| **AniDB** | `external_ids.anidb` (from AniList externalLinks or Jikan) | `"4563"` |
| **Kitsu** | `external_ids.kitsu` (from AniList externalLinks or manami) | `"4012"` |

## Status Enum Mapping

| Canonical Status | AniList | Jikan/MAL | MangaUpdates | manami |
|---|---|---|---|---|
| `finished` | FINISHED | Finished Airing | Contains "Complete" | FINISHED |
| `releasing` | RELEASING | Currently Airing / Publishing | Contains "Ongoing" | ONGOING |
| `hiatus` | HIATUS | On Hiatus | Contains "Hiatus" | — |
| `cancelled` | CANCELLED | — | Contains "Cancelled" | — |
| `upcoming` | NOT_YET_RELEASED | Not yet aired | — | UPCOMING |

## Key Findings

1. **AniList is the primary data source**: richest metadata, best coverage, consistent schema, no auth
2. **Jikan is unreliable for manga**: persistent 504 errors, upstream MAL scraping issues
3. **MangaUpdates is the primary manga enrichment**: adds categories, chapter counts, demographic
4. **manami-project is the ID mapping backbone**: 41k anime entries with cross-provider IDs
5. **Status enums must be canonicalized**: every source uses different string values
6. **Score normalization**: AniList 0-100, Jikan/MU 0-10 → store raw + normalized
7. **Staff names differ format**: "URASAWA Naoki" (MU) vs "Naoki Urasawa" (AniList)
