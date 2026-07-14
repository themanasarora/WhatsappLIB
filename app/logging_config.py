import json
import logging
import os
import sys
import time
from logging.handlers import RotatingFileHandler

from app.config import settings

_LOG_DIR = "logs"
_INTERACTION_LOGGER_NAME = "library.interaction"


class _JsonFormatter(logging.Formatter):
    def format(self, record: logging.LogRecord) -> str:
        payload = {
            "time": time.strftime("%Y-%m-%dT%H:%M:%S", time.localtime(record.created)),
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
        }
        if hasattr(record, "extra_fields"):
            payload.update(record.extra_fields)
        return json.dumps(payload, default=str)


def configure_logging() -> None:
    # Reply text includes emoji; Windows consoles default to a non-UTF-8 code
    # page and would otherwise raise UnicodeEncodeError when printing/logging it.
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8")

    os.makedirs(_LOG_DIR, exist_ok=True)

    root = logging.getLogger()
    root.setLevel(settings.log_level)

    console_handler = logging.StreamHandler()
    console_handler.setFormatter(logging.Formatter("%(asctime)s %(levelname)-8s %(name)s: %(message)s"))
    root.handlers = [console_handler]

    interaction_logger = logging.getLogger(_INTERACTION_LOGGER_NAME)
    interaction_logger.setLevel(logging.INFO)
    interaction_logger.propagate = True

    file_handler = RotatingFileHandler(
        os.path.join(_LOG_DIR, "interactions.jsonl"),
        maxBytes=5_000_000,
        backupCount=3,
        encoding="utf-8",
    )
    file_handler.setFormatter(_JsonFormatter())
    interaction_logger.addHandler(file_handler)


def log_interaction(**fields) -> None:
    logger = logging.getLogger(_INTERACTION_LOGGER_NAME)
    logger.info("interaction", extra={"extra_fields": fields})
