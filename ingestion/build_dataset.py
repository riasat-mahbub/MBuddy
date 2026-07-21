# Backward-compat wrapper — real implementation moved to ingestion/orchestration/
from ingestion.orchestration.build_dataset import (  # noqa: F401
    build_medium,
    build_medium_async,
    main,
)

if __name__ == "__main__":
    main()
