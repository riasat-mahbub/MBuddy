from dataclasses import dataclass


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
    SeedEntry("Frieren", "frieren", "anime", anilist_id=154587, mal_id=52991, notes="Correct AniList ID: 154587 (via MAL fallback)"),
    SeedEntry("Frieren", "frieren", "manga", anilist_id=118586, mal_id=126287, mangaupdates_title="Frieren", notes="Correct AniList ID discovered via title search"),
    SeedEntry("Vinland Saga", "vinland-saga", "anime", anilist_id=101348, mal_id=37521, notes="Historical seinen anime"),
    SeedEntry("Vinland Saga", "vinland-saga", "manga", anilist_id=30642, mal_id=642, mangaupdates_title="Vinland Saga", notes="Correct AniList ID: 30642"),
    SeedEntry("Berserk", "berserk", "anime", anilist_id=21560, mal_id=32379, notes="2016 anime, correct AniList ID: 21560"),
    SeedEntry("Berserk", "berserk", "manga", anilist_id=30002, mal_id=2, mangaupdates_title="Berserk", notes="Correct AniList ID: 30002"),
    SeedEntry("One Piece", "one-piece", "anime", anilist_id=21, mal_id=21, notes="Maximal data, >1000 episodes"),
    SeedEntry("One Piece", "one-piece", "manga", anilist_id=30013, mal_id=13, mangaupdates_title="One Piece", notes="Maximal data, >1000 chapters"),
    SeedEntry("Solo Leveling", "solo-leveling", "anime", anilist_id=151807, mal_id=52299, notes="Correct AniList ID: 151807"),
    SeedEntry("Solo Leveling", "solo-leveling", "manga", anilist_id=105398, mal_id=121496, mangaupdates_title="Solo Leveling", notes="Correct AniList ID: 105398 (Na Honjaman Level Up)"),
    SeedEntry("Monster", "monster", "anime", anilist_id=19, mal_id=19, notes="Complete psychological thriller"),
    SeedEntry("Monster", "monster", "manga", anilist_id=30001, mal_id=1, mangaupdates_title="Monster", notes="Complete classic"),
    SeedEntry("Fullmetal Alchemist", "fullmetal-alchemist", "anime", anilist_id=5114, mal_id=5114, notes="Brotherhood 2009"),
    SeedEntry("Fullmetal Alchemist", "fullmetal-alchemist", "manga", anilist_id=30025, mal_id=25, mangaupdates_title="Fullmetal Alchemist", notes="Correct AniList ID: 30025"),
    SeedEntry("Attack on Titan", "attack-on-titan", "anime", anilist_id=16498, mal_id=16498, notes="Global hit, finished"),
    SeedEntry("Attack on Titan", "attack-on-titan", "manga", anilist_id=53390, mal_id=23390, mangaupdates_title="Shingeki no Kyojin", notes="Correct AniList ID: 53390"),
    SeedEntry("Made in Abyss", "made-in-abyss", "anime", anilist_id=97986, mal_id=34599, notes="Dark fantasy"),
    SeedEntry("Made in Abyss", "made-in-abyss", "manga", anilist_id=86551, mal_id=91941, mangaupdates_title="Made in Abyss", notes="Correct AniList ID: 86551"),
    SeedEntry("Death Note", "death-note", "anime", anilist_id=1535, mal_id=1535, notes="Classic complete"),
    SeedEntry("Death Note", "death-note", "manga", anilist_id=30021, mal_id=21, mangaupdates_title="Death Note", notes="Correct AniList ID: 30021"),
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
