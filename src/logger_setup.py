"""
Centralized logging + performance metrics for Study Sphere.
Usage:
    from logger_setup import get_logger, log_metric, MetricsTimer

    logger = get_logger("rag")
    log_metric("retrieval_time_ms", 123.4, query="What is photosynthesis?")

    with MetricsTimer("answer_generation") as t:
        result = llm.invoke(prompt)
    # t.elapsed_ms available after block
"""

import logging
import logging.config
import os
import time
from contextlib import contextmanager
from pathlib import Path
from typing import Any

import yaml

_BASE_DIR = Path(__file__).resolve().parent.parent
_CONFIG_PATH = _BASE_DIR / "config" / "logging_config.yaml"
_LOG_DIR = _BASE_DIR / "logs"

_initialized = False


def _init_logging() -> None:
    global _initialized
    if _initialized:
        return

    _LOG_DIR.mkdir(exist_ok=True)

    if _CONFIG_PATH.exists():
        with open(_CONFIG_PATH, encoding="utf-8") as f:
            config = yaml.safe_load(f)
        # Resolve relative log file paths to absolute
        for handler in config.get("handlers", {}).values():
            if "filename" in handler:
                handler["filename"] = str(_BASE_DIR / handler["filename"])
        logging.config.dictConfig(config)
    else:
        logging.basicConfig(
            level=logging.DEBUG,
            format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
        )

    _initialized = True


def get_logger(name: str) -> logging.Logger:
    _init_logging()
    return logging.getLogger(f"studysphere.{name}")


# ── Metrics ────────────────────────────────────────────────────

_metrics_logger: logging.Logger | None = None


def _get_metrics_logger() -> logging.Logger:
    global _metrics_logger
    if _metrics_logger is None:
        _init_logging()
        _metrics_logger = logging.getLogger("studysphere.metrics")
    return _metrics_logger


def log_metric(event: str, value: float | int | str, **extra: Any) -> None:
    """Log a single numeric or string metric as a structured JSON line."""
    payload = {"event": event, "value": value, **extra}
    _get_metrics_logger().info(payload)


class MetricsTimer:
    """Context manager that measures elapsed time and logs it as a metric."""

    def __init__(self, event: str, **extra: Any) -> None:
        self.event = event
        self.extra = extra
        self.elapsed_ms: float = 0.0
        self._start: float = 0.0

    def __enter__(self) -> "MetricsTimer":
        self._start = time.perf_counter()
        return self

    def __exit__(self, *_: Any) -> None:
        self.elapsed_ms = (time.perf_counter() - self._start) * 1000
        log_metric(self.event, round(self.elapsed_ms, 2), **self.extra)
