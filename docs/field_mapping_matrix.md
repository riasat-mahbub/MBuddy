# Field Mapping Matrix (v2)

Canonical field mapping across AniList, Jikan/MAL, MangaUpdates, manami-project, Kitsu, and MAL API v2.

## Legend

| Symbol | Meaning |
|--------|---------|
| ✓ | Available and populated |
| ~ | Available but format differs |
| — | Not available |

## Core Fields

| Canonical Field | AniList | Jikan/MAL | MangaUpdates | manami-project | Kitsu | MAL API v2 | Notes |
|---|---|---|---|---|---|---|---|---|
| **titles.en** | `title.english` | `title_english` | `title` | — | `titles.en` / `titles.en_us` | `alternative_titles.en` | Kitsu JSON:API nested under `attributes.titles` |
| **titles.ja** | `title.native` | `title_japanese` | — | — | `titles.ja_jp` | `alternative_titles.ja` | MAL API v2: Japanese title in alternative_titles |
| **titles.romaji** | `title.romaji` | `title` | `title` | `title` | `titles.en_jp` | `title` | Kitsu uses `en_jp` as romaji |
| **synopsis** | `description` (HTML) | `synopsis` (HTML) | `description` (HTML) | — | `synopsis` / `description` (HTML) | `synopsis` | All use HTML. Must strip before embedding |
| **status** | Enum: FINISHED/RELEASING/CANCELLED/HIATUS | Enum: Finished Airing/Currently Airing/Not yet aired/Publishing | Descriptive text: "15 Volumes (Ongoing)" | Enum: FINISHED/ONGOING/UPCOMING | Enum: `finished`/`current`/`upcoming`/`unreleased` | Enum: `finished_airing`/`currently_airing`/`not_yet_aired`/`currently_publishing`/`finished`/`on_hiatus`/`discontinued` | **Need canonical enum + mapping table** |
| **genres** | `genres[]` (strings) | `genres[]` ({name, mal_id}) | `genres[]` ({genre}) | `tags[]` (strings) | Via `relationships.categories` (limited structure) | `genres[]` ({name}) | Kitsu categories are less rich; MAL API v2 good |
| **tags** | `tags[]` ({name, rank 0-100}) | — | `categories[]` ({category, votes}) | `tags[]` (strings only) | — | — | **Kitsu/MAL API v2 don't expose tags** |
| **score** | `averageScore` (0-100) | `score` (0-10, normalized ×10) | `bayesian_rating` (0-10, ×10) | `score.arithmeticMean` | `averageRating` (string %, e.g. "84.89") | `mean` (0-10, ×10) | Normalize all to 0-100 |
| **popularity** | `popularity` (int) | `popularity` (int) | `popularity_rank.month` | — | `popularityRank` (int) | `popularity` (int) | Consistent int comparision |
| **rank** | — | `rank` (int) | — | — | `ratingRank` (int) | `rank` (int) | Kitsu and MAL API v2 both provide rankings |
| **image_url** | `coverImage.large` | `images.jpg.large_image_url` | `image.url.original` | `picture` | `posterImage.large` / `posterImage.original` | `main_picture.large` | All have it, different paths |
| **adult** | `isAdult` (bool) | `rating` (PG-13/R+) | `hentai` (bool) | — | `nsfw` (bool) / `ageRating` (string) | `nsfw` (string: white/gray/black/r18) | Different semantics |
| **country** | `countryOfOrigin` (JP/KR/CN) | — | — | — | — | — | Only AniList provides this |

## Manga-Specific Fields

| Canonical Field | AniList | Jikan/MAL | MangaUpdates | Kitsu | MAL API v2 |
|---|---|---|---|---|---|
| **chapters** | `chapters` (int) | `chapters` (int) | `latest_chapter` (int) | `chapterCount` (int, often null for ongoing) | `num_chapters` (int) |
| **volumes** | `volumes` (int) | `volumes` (int) | — | `volumeCount` (int, often null) | `num_volumes` (int) |
| **demographic** | — | `demographics[]` | `type` (Manga/Manhwa/Manhua) | — | — |

## Anime-Specific Fields

| Canonical Field | AniList | Jikan/MAL | manami-project | Kitsu | MAL API v2 |
|---|---|---|---|---|---|
| **episodes** | `episodes` (int) | `episodes` (int) | `episodes` (int) | `episodeCount` (int) | `num_episodes` (int) |
| **duration** | `duration` (mins) | `duration` (string, "24 min per ep") | — | `episodeLength` (int, mins) | `average_episode_duration` (int, seconds) |
| **season** | `season` (SPRING/SUMMER/FALL/WINTER) | `season` (spring/summer/fall/winter) | `animeSeason.season` | `season` (string) | `start_season.season` (spring/summer/fall/winter) |
| **year** | `seasonYear` (int) | `year` (int) | `animeSeason.year` | `startDate[:4]` (from ISO date) | `start_season.year` (int) |
| **studios** | `studios.nodes[].name` | `studios[].name` | `studios[]` | — | `studios[].name` |
| **source_material** | `source` (MANGA/NOVEL/ORIGINAL/etc.) | `source` (Manga/Novel/Original/etc.) | — | — | `source` (manga/web_manga/novel/etc.) |

## Entity Fields

| Canonical Field | AniList | Jikan/MAL | MangaUpdates | Kitsu | MAL API v2 |
|---|---|---|---|---|---|
| **staff[].name** | `staff.edges[].node.name.full` | `staff[].person.name.full` | `authors[].name` | — | `authors[].node.{first_name,last_name}` (concatenated) |
| **staff[].role** | `staff.edges[].role` (string) | `staff[].positions[]` | `authors[].role` ("Author") | — | `authors[].role` |
| **characters[].name** | `characters.edges[].node.name.full` | `characters[].character.name.full` | — | — | — |
| **characters[].role** | `characters.edges[].role` (MAIN/SUPPORTING/BACKGROUND) | `characters[].role` (Main/Supporting) | — | — | — |

## External ID Mappings

| Provider | How to Extract | Kitsu | MAL API v2 |
|---|---|---|---|---|
| **AniList** | `external_ids.anilist` | — | — |
| **MAL** | `external_ids.mal` (from `idMal`, Jikan, or MAL API v2) | Via mappings: `GET /mappings?filter[externalSite]=myanimelist%2F{manga|anime}&filter[externalId]={mal_id}` | `id` field is the MAL ID |
| **MangaUpdates** | `external_ids.mangaupdates` (from search or AniList externalLinks) | — | — |
| **AniDB** | `external_ids.anidb` (from AniList externalLinks or Jikan) | Via mappings: `myanimelist`/`anidb` filters | — |
| **Kitsu** | `external_ids.kitsu` (from AniList externalLinks, manami, or Kitsu API) | `id` field is the Kitsu ID | — |
| **ANN** | Phase 2 (XML API) | — | — |

## Status Enum Mapping

| Canonical Status | AniList | Jikan/MAL | MangaUpdates | manami | Kitsu | MAL API v2 |
|---|---|---|---|---|---|---|---|
| `finished` | FINISHED | Finished Airing | Contains "Complete" | FINISHED | `finished` | `finished_airing` / `finished` |
| `releasing` | RELEASING | Currently Airing / Publishing | Contains "Ongoing" | ONGOING | `current` | `currently_airing` / `currently_publishing` |
| `hiatus` | HIATUS | On Hiatus | Contains "Hiatus" | — | — | `on_hiatus` |
| `cancelled` | CANCELLED | — | Contains "Cancelled" | — | `unreleased` | `discontinued` |
| `upcoming` | NOT_YET_RELEASED | Not yet aired | — | UPCOMING | `upcoming` | `not_yet_aired` |

## Key Findings

1. **AniList is the primary data source**: richest metadata, best coverage, consistent schema, no auth
2. **Jikan is unreliable for manga**: persistent 504 errors, upstream MAL scraping issues (confirmed Oct 2026 shutdown)
3. **MangaUpdates is the primary manga enrichment**: adds categories, chapter counts, demographic
4. **manami-project is the ID mapping backbone**: 41k anime entries with cross-provider IDs
5. **Status enums must be canonicalized**: every source uses different string values
6. **Score normalization**: AniList 0-100, Jikan/MU 0-10, Kitsu string % → store raw + normalized 0-100
7. **Staff names differ format**: "URASAWA Naoki" (MU) vs "Naoki Urasawa" (AniList/MAL API v2)
8. **MAL API v2 replaces Jikan for core MAL data**: 20/20 seed entries fetched successfully, no auth OAuth needed, only `X-MAL-CLIENT-ID` header
9. **Kitsu confirmed viable**: 20/20 seed entries fetched via MAL ID lookup; JSON:API format with rich `relationships`/`included` for mappings
10. **Neither Kitsu nor MAL API v2 expose tags**: AniList remains the only source for structured tags with rank 0-100
