from __future__ import annotations

import logging
import os
from typing import Any

import structlog

SECRET_MARKERS = ("api_key", "token", "secret", "password", "webhook_url")


def _scrub_secrets(_: Any, __: str, event_dict: dict[str, Any]) -> dict[str, Any]:
    for key in list(event_dict):
        if any(marker in key.lower() for marker in SECRET_MARKERS):
            event_dict[key] = "[redacted]"
    return event_dict


def configure_logging(log_level: str | None = None, env: str | None = None) -> None:
    level_name = (log_level or os.getenv("DEAL_MONITOR_LOG_LEVEL") or "INFO").upper()
    level = getattr(logging, level_name, logging.INFO)
    runtime_env = env or os.getenv("DEAL_MONITOR_ENV", "dev")

    logging.basicConfig(level=level, format="%(message)s")
    renderer = (
        structlog.processors.JSONRenderer()
        if runtime_env.lower() in {"prod", "production"}
        else structlog.dev.ConsoleRenderer()
    )
    structlog.configure(
        processors=[
            structlog.contextvars.merge_contextvars,
            structlog.processors.add_log_level,
            structlog.processors.TimeStamper(fmt="iso"),
            _scrub_secrets,
            renderer,
        ],
        wrapper_class=structlog.make_filtering_bound_logger(level),
        cache_logger_on_first_use=True,
    )


def bind_run_context(run_id: str | None = None, deal_id: str | None = None) -> None:
    values: dict[str, str] = {}
    if run_id is not None:
        values["run_id"] = run_id
    if deal_id is not None:
        values["deal_id"] = deal_id
    structlog.contextvars.bind_contextvars(**values)


def get_logger(name: str) -> structlog.BoundLogger:
    return structlog.get_logger(name)
