from dataclasses import dataclass


@dataclass
class SeedEntry:
    name: str
    slug: str
    medium: str
    anilist_id: int | None = None
    mal_id: int | None = None
    kitsu_id: int | None = None
    mangaupdates_title: str | None = None
    notes: str = ""


SEED_ENTRIES: list[SeedEntry] = [
    # === Phase 0 — Original 10 mainstream seeds (both-medium) ===
    SeedEntry("Frieren", "frieren", "anime",
              anilist_id=154587, mal_id=52991, kitsu_id=46474),
    SeedEntry("Frieren", "frieren", "manga",
              anilist_id=118586, mal_id=126287, kitsu_id=56355,
              mangaupdates_title="Frieren"),
    SeedEntry("Vinland Saga", "vinland-saga", "anime",
              anilist_id=101348, mal_id=37521, kitsu_id=41084),
    SeedEntry("Vinland Saga", "vinland-saga", "manga",
              anilist_id=30642, mal_id=642, kitsu_id=1456,
              mangaupdates_title="Vinland Saga"),
    SeedEntry("Berserk", "berserk", "anime",
              anilist_id=21560, mal_id=32379, kitsu_id=11655),
    SeedEntry("Berserk", "berserk", "manga",
              anilist_id=30002, mal_id=2, kitsu_id=8,
              mangaupdates_title="Berserk"),
    SeedEntry("One Piece", "one-piece", "anime",
              anilist_id=21, mal_id=21, kitsu_id=12),
    SeedEntry("One Piece", "one-piece", "manga",
              anilist_id=30013, mal_id=13, kitsu_id=38,
              mangaupdates_title="One Piece"),
    SeedEntry("Solo Leveling", "solo-leveling", "anime",
              anilist_id=151807, mal_id=52299, kitsu_id=46231),
    SeedEntry("Solo Leveling", "solo-leveling", "manga",
              anilist_id=105398, mal_id=121496, kitsu_id=54114,
              mangaupdates_title="Solo Leveling"),
    SeedEntry("Monster", "monster", "anime",
              anilist_id=19, mal_id=19, kitsu_id=10),
    SeedEntry("Monster", "monster", "manga",
              anilist_id=30001, mal_id=1, kitsu_id=4,
              mangaupdates_title="Monster"),
    SeedEntry("Fullmetal Alchemist", "fullmetal-alchemist", "anime",
              anilist_id=5114, mal_id=5114, kitsu_id=3936),
    SeedEntry("Fullmetal Alchemist", "fullmetal-alchemist", "manga",
              anilist_id=30025, mal_id=25, kitsu_id=66,
              mangaupdates_title="Fullmetal Alchemist"),
    SeedEntry("Attack on Titan", "attack-on-titan", "anime",
              anilist_id=16498, mal_id=16498, kitsu_id=7442),
    SeedEntry("Attack on Titan", "attack-on-titan", "manga",
              anilist_id=53390, mal_id=23390, kitsu_id=14916,
              mangaupdates_title="Shingeki no Kyojin"),
    SeedEntry("Made in Abyss", "made-in-abyss", "anime",
              anilist_id=97986, mal_id=34599, kitsu_id=13273),
    SeedEntry("Made in Abyss", "made-in-abyss", "manga",
              anilist_id=86551, mal_id=91941, kitsu_id=38449,
              mangaupdates_title="Made in Abyss"),
    SeedEntry("Death Note", "death-note", "anime",
              anilist_id=1535, mal_id=1535, kitsu_id=1376),
    SeedEntry("Death Note", "death-note", "manga",
              anilist_id=30021, mal_id=21, kitsu_id=57,
              mangaupdates_title="Death Note"),

    # === Phase 0.5 — Niche entries (genre/demographic expansion) ===
    # NOTE: IDs resolved via AniList TITLE SEARCH (not idMal — unreliable)
    SeedEntry("Planetes", "planetes", "anime",
              anilist_id=329, mal_id=329, kitsu_id=296),
    SeedEntry("Planetes", "planetes", "manga",
              anilist_id=30481, mal_id=481, kitsu_id=1091,
              mangaupdates_title="Planetes"),
    SeedEntry("Girls' Last Tour", "girls-last-tour", "anime",
              anilist_id=99420, mal_id=35838, kitsu_id=13597),
    SeedEntry("Girls' Last Tour", "girls-last-tour", "manga",
              anilist_id=85412, mal_id=72467, kitsu_id=25931,
              mangaupdates_title="Shoujo Shuumatsu Ryokou"),
    SeedEntry("Dorohedoro", "dorohedoro", "anime",
              anilist_id=105228, mal_id=38668, kitsu_id=42040),
    SeedEntry("Dorohedoro", "dorohedoro", "manga",
              anilist_id=31133, mal_id=1133, kitsu_id=2435,
              mangaupdates_title="Dorohedoro"),
    SeedEntry("Wotakoi", "wotakoi", "anime",
              anilist_id=99578, mal_id=35968, kitsu_id=13660),
    SeedEntry("Wotakoi", "wotakoi", "manga",
              anilist_id=86717, mal_id=89087, kitsu_id=36095,
              mangaupdates_title="Wotakoi"),
    SeedEntry("Kids on the Slope", "sakamichi-no-apollon", "anime",
              anilist_id=12531, mal_id=12531, kitsu_id=6760),
    SeedEntry("Kids on the Slope", "sakamichi-no-apollon", "manga",
              anilist_id=58393, mal_id=28393, kitsu_id=22065,
              mangaupdates_title="Sakamichi no Apollon"),

    # === Phase 0.5 — Manga-only entries ===
    SeedEntry("Oyasumi Punpun", "oyasumi-punpun", "manga",
              anilist_id=34632, mal_id=4632, kitsu_id=9964,
              mangaupdates_title="Oyasumi Punpun"),
    SeedEntry("Homunculus", "homunculus", "manga",
              anilist_id=30936, mal_id=936, kitsu_id=2041,
              mangaupdates_title="Homunculus"),
    SeedEntry("The Climber", "the-climber", "manga",
              anilist_id=37375, mal_id=7375, kitsu_id=15190,
              mangaupdates_title="Kokou no Hito"),

    # === Phase 0.5 — Divergent adaptation pairs ===
    SeedEntry("Tokyo Ghoul", "tokyo-ghoul", "anime",
              anilist_id=20605, mal_id=22319, kitsu_id=8271),
    SeedEntry("Tokyo Ghoul", "tokyo-ghoul", "manga",
              anilist_id=63327, mal_id=33327, kitsu_id=7176,
              mangaupdates_title="Tokyo Ghoul"),
    SeedEntry("The Promised Neverland", "promised-neverland", "anime",
              anilist_id=101759, mal_id=37779, kitsu_id=41312),
    SeedEntry("The Promised Neverland", "promised-neverland", "manga",
              anilist_id=87423, mal_id=100128, kitsu_id=38047,
              mangaupdates_title="Yakusoku no Neverland"),

    # === Phase 0.5 — Anime-only entries (original anime, no manga source) ===
    SeedEntry("Sora yori mo Tooi Basho", "sora-yori", "anime",
              anilist_id=99426, mal_id=35839, kitsu_id=13615),
    SeedEntry("Samurai Champloo", "samurai-champloo", "anime",
              anilist_id=205, mal_id=205, kitsu_id=181),
    SeedEntry("The Tatami Galaxy", "tatami-galaxy", "anime",
              anilist_id=7785, mal_id=7785, kitsu_id=5122),

    # === Phase 0.5 — Deep niche entries (adds obscure long-tail data) ===
    SeedEntry("Yokohama Kaidashi Kikou", "yokohama-kaidashi-kikou", "manga",
              anilist_id=30004, mal_id=4, kitsu_id=17,
              mangaupdates_title="Yokohama Kaidashi Kikou"),
    SeedEntry("Kuuchuu Buranko", "kuuchuu-buranko", "anime",
              anilist_id=6774, mal_id=6774, kitsu_id=4710),
    SeedEntry("Emma", "emma", "manga",
              anilist_id=30729, mal_id=729, kitsu_id=1609,
              mangaupdates_title="Emma"),
]


ENTRIES_BY_SLUG: dict[str, list[SeedEntry]] = {}
for e in SEED_ENTRIES:
    ENTRIES_BY_SLUG.setdefault(e.slug, []).append(e)


def get_anilist_ids() -> list[tuple[str, int, str]]:
    return [(e.slug, e.anilist_id, e.medium) for e in SEED_ENTRIES if e.anilist_id]


def get_mal_ids() -> list[tuple[str, int, str]]:
    return [(e.slug, e.mal_id, e.medium) for e in SEED_ENTRIES if e.mal_id]


def get_kitsu_ids() -> list[tuple[str, int, str]]:
    return [(e.slug, e.kitsu_id, e.medium) for e in SEED_ENTRIES if e.kitsu_id]


def get_mangaupdates_titles() -> list[tuple[str, str]]:
    return [(e.slug, e.mangaupdates_title) for e in SEED_ENTRIES if e.mangaupdates_title]
