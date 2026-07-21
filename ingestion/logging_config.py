import json
import logging
from datetime import datetime, timezone
from pathlib import Path


class StructuredLogger:
    def __init__(self, log_dir: str | Path):
        self.log_dir = Path(log_dir)
        self.log_dir.mkdir(parents=True, exist_ok=True)
        self.log_path = self.log_dir / "fetch.jsonl"
        self._file = open(self.log_path, "a", encoding="utf-8")

    def log(self, event: str, **kwargs):
        record = {
            "ts": datetime.now(timezone.utc).isoformat(),
            "event": event,
            **kwargs,
        }
        line = json.dumps(record, ensure_ascii=False, default=str)
        self._file.write(line + "\n")
        self._file.flush()

    def close(self):
        self._file.close()


_root_logger = logging.getLogger("ingestion")


def setup_stdout_logging(level=logging.INFO):
    handler = logging.StreamHandler()
    handler.setFormatter(logging.Formatter(
        "%(asctime)s [%(name)s] %(levelname)s: %(message)s",
        datefmt="%H:%M:%S",
    ))
    _root_logger.addHandler(handler)
    _root_logger.setLevel(level)
    return _root_logger
