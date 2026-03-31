import logging
import sys
from logging.handlers import RotatingFileHandler
from pathlib import Path

import structlog

from app.config import settings

LOG_DIR = Path("/app/logs")
LOG_DIR.mkdir(parents=True, exist_ok=True)

SENSITIVE_FIELDS = {"password", "api_key", "token", "secret", "secret_key", "password_hash"}
MAX_CONTENT_LENGTH = 100


def mask_sensitive_data(_logger, _method_name, event_dict):
    for key in list(event_dict.keys()):
        if key.lower() in SENSITIVE_FIELDS:
            event_dict[key] = "***MASKED***"
        elif isinstance(event_dict[key], str) and len(event_dict[key]) > MAX_CONTENT_LENGTH:
            event_dict[key] = event_dict[key][:MAX_CONTENT_LENGTH] + "...(truncated)"
    return event_dict


def setup_logging():
    log_level = getattr(logging, settings.LOG_LEVEL.upper(), logging.INFO)

    file_handler = RotatingFileHandler(
        LOG_DIR / "app.log",
        maxBytes=10 * 1024 * 1024,
        backupCount=5,
        encoding="utf-8",
    )
    file_handler.setLevel(log_level)

    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setLevel(log_level)

    logging.basicConfig(level=log_level, handlers=[file_handler, console_handler], format="%(message)s")

    structlog.configure(
        processors=[
            structlog.contextvars.merge_contextvars,
            structlog.stdlib.filter_by_level,
            structlog.stdlib.add_logger_name,
            structlog.stdlib.add_log_level,
            structlog.stdlib.PositionalArgumentsFormatter(),
            structlog.processors.TimeStamper(fmt="iso"),
            structlog.processors.StackInfoRenderer(),
            mask_sensitive_data,
            structlog.processors.format_exc_info,
            structlog.processors.UnicodeDecoder(),
            structlog.processors.JSONRenderer(),
        ],
        wrapper_class=structlog.stdlib.BoundLogger,
        context_class=dict,
        logger_factory=structlog.stdlib.LoggerFactory(),
        cache_logger_on_first_use=True,
    )
