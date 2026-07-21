from typing import Any


CANONICAL_KEYS = [
    "source", "source_id", "media_type",
    "titles", "synopsis", "status",
    "genres", "tags",
    "staff", "characters",
    "relations", "external_ids",
    "chapters", "volumes", "last_released_chapter",
    "episodes", "duration", "season", "year",
    "studios", "producers", "source_material",
    "score", "raw_score", "popularity", "rank",
    "image_url", "adult", "country",
    "demographic",
]


def empty_canonical() -> dict[str, Any]:
    return {k: None for k in CANONICAL_KEYS}
