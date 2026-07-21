import asyncio
import logging
import sys

from ingestion.seed_entries import SEED_ENTRIES
from ingestion.orchestration.logging_config import setup_stdout_logging
from ingestion.orchestration.orchestrator import FetchOrchestrator

logger = setup_stdout_logging()


def build_medium(
    medium: str,
    sources: list[str],
    client_id: str | None = None,
    entries: list | None = None,
    skip_existing: bool = True,
    output_dir: str = "data/full",
    resume: bool = False,
) -> dict:
    orch = FetchOrchestrator(
        medium=medium,
        sources=sources,
        output_dir=output_dir,
        client_id=client_id,
        entries=entries or SEED_ENTRIES,
        resume=resume,
    )
    return orch.run()


async def build_medium_async(
    medium: str,
    sources: list[str],
    client_id: str | None = None,
    entries: list | None = None,
    skip_existing: bool = True,
    output_dir: str = "data/full",
    resume: bool = False,
    concurrency: int = 1,
) -> dict:
    orch = FetchOrchestrator(
        medium=medium,
        sources=sources,
        output_dir=output_dir,
        client_id=client_id,
        entries=entries or SEED_ENTRIES,
        resume=resume,
        concurrency=concurrency,
    )
    return await orch.arun()


def main():
    import argparse
    parser = argparse.ArgumentParser(description="Build dataset from multiple sources")
    parser.add_argument("--medium", choices=["anime", "manga"], required=True)
    parser.add_argument("--sources", default="anilist,kitsu,mal,mangaupdates",
                        help="Comma-separated source list")
    parser.add_argument("--client-id", default=None,
                        help="MAL API v2 client ID")
    parser.add_argument("--async", dest="use_async", action="store_true",
                        help="Use async fetchers")
    parser.add_argument("--no-skip", dest="skip_existing", action="store_false",
                        help="Re-fetch even if file exists (ignored with --resume)")
    parser.add_argument("--output-dir", default="data/full",
                        help="Output directory (default: data/full)")
    parser.add_argument("--resume", action="store_true",
                        help="Resume from last checkpoint (retries all failed entries)")
    parser.add_argument("--concurrency", type=int, default=1,
                        help="Max concurrent fetches per source (async only, default: 1)")
    args = parser.parse_args()

    sources = [s.strip() for s in args.sources.split(",")]

    kwargs = dict(
        medium=args.medium,
        sources=sources,
        client_id=args.client_id,
        output_dir=args.output_dir,
        resume=args.resume,
    )

    if args.use_async:
        results = asyncio.run(build_medium_async(**kwargs, concurrency=args.concurrency))
    else:
        results = build_medium(**kwargs)

    total_s = sum(s["completed"] for s in results.values())
    total_f = sum(s["failed"] for s in results.values())
    print(f"\n{'='*50}")
    print(f"Dataset build complete for {args.medium}")
    print(f"Total: {total_s} ok, {total_f} failed")
    for src, s in results.items():
        print(f"  {src}: {s['completed']}/{s['total']} ({s['failed']} failed, {s['pending']} pending)")


if __name__ == "__main__":
    main()
