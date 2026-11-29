"""JSON logs with an allow-list. Coordinates, profiles, and chat text are not fields."""

import json
import logging

_FIELDS = ("request_id", "route", "status", "latency_ms", "cache", "narrative_source", "event")


class SafeFormatter(logging.Formatter):
    """Why: a formatter that drops unknown extras cannot leak a body someone attached later."""

    def format(self, record: logging.LogRecord) -> str:
        """Why: the log line is built from an allow-list, so a new extra cannot become a field."""
        payload: dict[str, object] = {"level": record.levelname, "event": record.getMessage()[:160]}
        for key in _FIELDS:
            if hasattr(record, key):
                payload[key] = getattr(record, key)
        return json.dumps(payload, default=str)


def configure_logging() -> None:
    """Why: every process uses the same allow-listed logger instead of ad-hoc prints."""
    handler = logging.StreamHandler()
    handler.setFormatter(SafeFormatter())
    logger = logging.getLogger("airally")
    logger.handlers = [handler]
    logger.setLevel(logging.INFO)
    logger.propagate = False


def get_logger() -> logging.Logger:
    """Why: callers share one logger so the formatter cannot be skipped by accident."""
    return logging.getLogger("airally")
