"""Central logging: console + rotating-friendly file under reports/."""
from __future__ import annotations

import logging
import os
from pathlib import Path

LOG_FORMAT = "%(asctime)s | %(levelname)-7s | %(name)s | %(message)s"


def get_logger(name: str) -> logging.Logger:
    return logging.getLogger(f"qualivra.{name}")


def configure_logging(log_dir: Path, level: str | None = None) -> None:
    """Idempotent; safe to call from every xdist worker (each gets its own file)."""
    root = logging.getLogger("qualivra")
    if root.handlers:
        return
    root.setLevel((level or os.getenv("QA_LOG_LEVEL", "INFO")).upper())
    root.propagate = False

    log_dir.mkdir(parents=True, exist_ok=True)
    worker = os.getenv("PYTEST_XDIST_WORKER", "main")
    file_handler = logging.FileHandler(log_dir / f"run-{worker}.log", encoding="utf-8")
    console = logging.StreamHandler()
    for handler in (file_handler, console):
        handler.setFormatter(logging.Formatter(LOG_FORMAT))
        root.addHandler(handler)
