from ingestion.orchestration.dataset_seed import (
    seed_anilist,
    seed_anilist_async,
    seed_kitsu,
    seed_kitsu_async,
    seed_mal,
    seed_mangaupdates,
    seed_manami,
)

_SOURCE_FNS = {
    "anilist": (seed_anilist, seed_anilist_async),
    "kitsu": (seed_kitsu, seed_kitsu_async),
    "mal": (seed_mal, None),
    "mangaupdates": (seed_mangaupdates, None),
    "manami": (seed_manami, None),
}


def build_medium(
    medium,
    sources,
    *,
    client_id=None,
    entries=None,
    data_dir="data/discovery",
    db_path=None,
):
    results = {}
    for source in sources:
        fn = _SOURCE_FNS[source][0]
        kwargs = dict(entries=entries, data_dir=data_dir, db_path=db_path)
        if source == "manami":
            ok, fail = fn(data_dir=data_dir)
        elif source == "mal":
            if not client_id:
                raise ValueError("client_id required for mal source")
            ok, fail = fn(medium, client_id=client_id, **kwargs)
        elif source == "mangaupdates":
            ok, fail = fn(**kwargs)
        else:
            ok, fail = fn(medium, **kwargs)
        results[source] = {"completed": ok, "failed": fail, "total": ok + fail}
    return results


async def build_medium_async(
    medium,
    sources,
    *,
    client_id=None,
    entries=None,
    data_dir="data/discovery",
    db_path=None,
):
    results = {}
    for source in sources:
        fn = _SOURCE_FNS[source][1]
        if fn is None:
            raise ValueError(f"No async variant for source '{source}'")
        kwargs = dict(entries=entries, data_dir=data_dir, db_path=db_path)
        if source == "manami":
            ok, fail = await fn(data_dir=data_dir)
        elif source == "mal":
            if not client_id:
                raise ValueError("client_id required for mal source")
            ok, fail = await fn(medium, client_id=client_id, **kwargs)
        elif source == "mangaupdates":
            ok, fail = await fn(**kwargs)
        else:
            ok, fail = await fn(medium, **kwargs)
        results[source] = {"completed": ok, "failed": fail, "total": ok + fail}
    return results
