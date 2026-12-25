"""Centralized logging configuration."""

import logging
import sys


def configure_logging(level: str = "INFO") -> None:
    """Configure root and application logging with a clean, consistent format."""
    numeric_level = getattr(logging, level.upper(), logging.INFO)
    logging.basicConfig(
        level=numeric_level,
        format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
        stream=sys.stdout,
        force=True,
    )
    # Prevent verbose third-party debug noise while keeping app logs clear
    logging.getLogger("uvicorn.access").setLevel(numeric_level)


def get_logger(name: str) -> logging.Logger:
    """Return a named logger."""
    return logging.getLogger(name)
