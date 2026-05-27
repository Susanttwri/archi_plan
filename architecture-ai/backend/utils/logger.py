# backend/utils/logger.py
# Purpose: Centralized logging configuration
# Author: ArchVastu Team | Date: 2026-05-27

"""Configure application-wide logging."""

import logging
import os
from pathlib import Path


def setup_logging(log_level: str | None = None, log_file: str | None = None) -> logging.Logger:
    """
    Configure root logger with console and optional file handlers.

    Args:
        log_level: Logging level string (DEBUG, INFO, etc.)
        log_file: Optional path to log file

    Returns:
        Configured root logger instance
    """
    level_name = (log_level or os.getenv("LOG_LEVEL", "INFO")).upper()
    level = getattr(logging, level_name, logging.INFO)
    log_path = log_file or os.getenv("LOG_FILE", "logs/app.log")

    Path(log_path).parent.mkdir(parents=True, exist_ok=True)

    formatter = logging.Formatter(
        "%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )

    root = logging.getLogger("archvastu")
    root.setLevel(level)
    root.handlers.clear()

    console = logging.StreamHandler()
    console.setFormatter(formatter)
    root.addHandler(console)

    try:
        file_handler = logging.FileHandler(log_path, encoding="utf-8")
        file_handler.setFormatter(formatter)
        root.addHandler(file_handler)
    except OSError:
        root.warning("Could not create log file at %s", log_path)

    return root


def get_logger(name: str) -> logging.Logger:
    """Return a child logger under the archvastu namespace."""
    return logging.getLogger(f"archvastu.{name}")
