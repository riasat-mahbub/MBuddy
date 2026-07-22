import logging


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