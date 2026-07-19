from dataclasses import dataclass, field


@dataclass
class SeedEntry:
    name: str
    slug: str
    medium: str
    anilist_id: int | None = None
    mal_id: int | None = None
    mangaupdates_title: str | None = None
    notes: str = ""


SEED_ENTRIES: list[SeedEntry] = [
    SeedEntry("Frieren", "frieren", "anime", anilist_id=52991, mal_id=52991, notes="Top-ranked slice-of-life fantasy"),
    SeedEntry("Frieren", "frieren", "manga", anilist_id=85140, mal_id=70253, mangaupdates_title="Frieren", notes="Manga source for the anime"),
    SeedEntry("Vinland Saga", "vinland-saga", "anime", anilist_id=101348, mal_id=37521, notes="Historical seinen anime"),
    SeedEntry("Vinland Saga", "vinland-saga", "manga", anilist_id=85142, mal_id=642, mangaupdates_title="Vinland Saga", notes="Manga ongoing, anime finished S2"),
    SeedEntry("Berserk", "berserk", "anime", anilist_id=101922, mal_id=39567, notes="2016 adaptation, different from 1997"),
    SeedEntry("Berserk", "berserk", "manga", anilist_id=30173, mal_id=2, mangaupdates_title="Berserk", notes="Long-running, multiple adaptations"),
    SeedEntry("One Piece", "one-piece", "anime", anilist_id=21, mal_id=21, notes="Maximal data entry, >1000 episodes"),
    SeedEntry("One Piece", "one-piece", "manga", anilist_id=30013, mal_id=13, mangaupdates_title="One Piece", notes="Also maximal manga entry, >1000 chapters"),
    SeedEntry("Solo Leveling", "solo-leveling", "anime", anilist_id=172092, mal_id=52299, notes="Korean manhwa adaptation"),
    SeedEntry("Solo Leveling", "solo-leveling", "manga", anilist_id=105231, mal_id=146984, mangaupdates_title="Solo Leveling", notes="Manhwa, Korean origin"),
    SeedEntry("Monster", "monster", "anime", anilist_id=19, mal_id=19, notes="Complete psychological thriller"),
    SeedEntry("Monster", "monster", "manga", anilist_id=30001, mal_id=1, mangaupdates_title="Monster", notes="Complete, classic"),
    SeedEntry("Fullmetal Alchemist", "fullmetal-alchemist", "anime", anilist_id=5114, mal_id=5114, notes="2009 Brotherhood version"),
    SeedEntry("Fullmetal Alchemist", "fullmetal-alchemist", "manga", anilist_id=30005, mal_id=25, mangaupdates_title="Fullmetal Alchemist", notes="Source material"),
    SeedEntry("Attack on Titan", "attack-on-titan", "anime", anilist_id=16498, mal_id=16498, notes="Massive global hit, finished"),
    SeedEntry("Attack on Titan", "attack-on-titan", "manga", anilist_id=30090, mal_id=23390, mangaupdates_title="Shingeki no Kyojin", notes="Recently finished"),
    SeedEntry("Made in Abyss", "made-in-abyss", "anime", anilist_id=97986, mal_id=34599, notes="Niche, dark fantasy"),
    SeedEntry("Made in Abyss", "made-in-abyss", "manga", anilist_id=86284, mal_id=70707, mangaupdates_title="Made in Abyss", notes="Ongoing manga"),
    SeedEntry("Death Note", "death-note", "anime", anilist_id=1535, mal_id=1535, notes="Classic, complete"),
    SeedEntry("Death Note", "death-note", "manga", anilist_id=30004, mal_id=21, mangaupdates_title="Death Note", notes="Classic manga complete"),
]


ENTRIES_BY_SLUG: dict[str, list[SeedEntry]] = {}
for e in SEED_ENTRIES:
    ENTRIES_BY_SLUG.setdefault(e.slug, []).append(e)


def get_anilist_ids() -> list[tuple[str, int, str]]:
    return [(e.slug, e.anilist_id, e.medium) for e in SEED_ENTRIES if e.anilist_id]


def get_mal_ids() -> list[tuple[str, int, str]]:
    return [(e.slug, e.mal_id, e.medium) for e in SEED_ENTRIES if e.mal_id]


def get_mangaupdates_titles() -> list[tuple[str, str]]:
    return [(e.slug, e.mangaupdates_title) for e in SEED_ENTRIES if e.mangaupdates_title]


def get_manami_search_terms() -> list[str]:
    return sorted({e.name for e in SEED_ENTRIES})


ANIME_SLUGS: list[str] = sorted({e.slug for e in SEED_ENTRIES if e.medium == "anime"})
MANGA_SLUGS: list[str] = sorted({e.slug for e in SEED_ENTRIES if e.medium == "manga"})
ALL_SLUGS: list[str] = sorted({e.slug for e in SEED_ENTRIES})
