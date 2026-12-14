"""Shared console and persistent-file logging configuration."""

from __future__ import annotations

import logging
from pathlib import Path

LOG_FILE = Path(__file__).resolve().parent.parent / "logs" / "study-tutor.log"
_HANDLER_MARKER = "_study_tutor_logging_handler"


def configure_logging(log_file: Path | None = None) -> Path:
    """Append application logs to a shared file and keep them visible in the console."""
    path = log_file or LOG_FILE
    path.parent.mkdir(parents=True, exist_ok=True)

    root_logger = logging.getLogger()
    root_logger.setLevel(logging.INFO)
    for handler in tuple(root_logger.handlers):
        if getattr(handler, _HANDLER_MARKER, False):
            root_logger.removeHandler(handler)
            handler.close()

    formatter = logging.Formatter(
        "%(asctime)s %(levelname)s [%(name)s] %(message)s"
    )
    handlers: tuple[logging.Handler, ...] = (
        logging.StreamHandler(),
        logging.FileHandler(path, mode="a", encoding="utf-8"),
    )
    for handler in handlers:
        handler.setFormatter(formatter)
        setattr(handler, _HANDLER_MARKER, True)
        root_logger.addHandler(handler)

    return path
