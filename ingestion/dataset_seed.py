# Backward-compat wrapper — real implementation moved to ingestion/orchestration/
from ingestion.orchestration.dataset_seed import (  # noqa: F401
    seed_anilist,
    seed_anilist_async,
    seed_kitsu,
    seed_kitsu_async,
    seed_mal,
    seed_mangaupdates,
    seed_manami,
    seed_all,
    main,
)

if __name__ == "__main__":
    main()
