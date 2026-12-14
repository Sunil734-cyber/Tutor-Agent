"""Tests for persistent backend logging."""

from __future__ import annotations

import logging
from pathlib import Path

from shared.logging_config import configure_logging


def test_configure_logging_appends_to_file(tmp_path: Path) -> None:
    root_logger = logging.getLogger()
    previous_level = root_logger.level
    log_file = tmp_path / "logs" / "study-tutor.log"

    try:
        configured_path = configure_logging(log_file)
        logging.getLogger("test.study_tutor").info("first log entry")
        configure_logging(configured_path)
        logging.getLogger("test.study_tutor").info("second log entry")

        for handler in root_logger.handlers:
            if getattr(handler, "_study_tutor_logging_handler", False):
                handler.flush()

        contents = log_file.read_text(encoding="utf-8")
        assert "first log entry" in contents
        assert "second log entry" in contents
    finally:
        for handler in tuple(root_logger.handlers):
            if getattr(handler, "_study_tutor_logging_handler", False):
                root_logger.removeHandler(handler)
                handler.close()
        root_logger.setLevel(previous_level)
