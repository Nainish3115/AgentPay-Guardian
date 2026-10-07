import json
import logging
import sys
from contextvars import ContextVar
from datetime import UTC, datetime
from typing import Any

# Context variable for request correlation
request_id_ctx_var: ContextVar[str | None] = ContextVar("request_id", default=None)

SENSITIVE_KEYS = {"password", "hashed_password", "token", "access_token", "secret", "authorization"}

class JSONFormatter(logging.Formatter):
    def format(self, record: logging.LogRecord) -> str:
        log_record = {
            "timestamp": datetime.fromtimestamp(record.created, tz=UTC).isoformat(),
            "level": record.levelname,
            "event": record.getMessage(),
            "logger": record.name,
        }
        
        req_id = request_id_ctx_var.get()
        if req_id:
            log_record["request_id"] = req_id

        if hasattr(record, "props") and isinstance(record.props, dict):
            for key, value in record.props.items():
                if any(sensitive in key.lower() for sensitive in SENSITIVE_KEYS):
                    log_record[key] = "***REDACTED***"
                else:
                    log_record[key] = value

        if record.exc_info:
            log_record["exception"] = self.formatException(record.exc_info)

        return json.dumps(log_record)

def get_logger(name: str) -> logging.Logger:
    logger = logging.getLogger(name)
    if not logger.handlers:
        handler = logging.StreamHandler(sys.stdout)
        handler.setFormatter(JSONFormatter())
        logger.addHandler(handler)
        logger.setLevel(logging.INFO)
    return logger

def log_event(logger: logging.Logger, level: int, event: str, **kwargs: Any) -> None:
    logger.log(level, event, extra={"props": kwargs})
