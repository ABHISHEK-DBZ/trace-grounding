from __future__ import annotations

import logging
import os
import re
from typing import Iterable


_SECRET_ENV_KEYS = (
    "GEMINI_API_KEY",
    "OPENAI_API_KEY",
    "ANTHROPIC_API_KEY",
    "OPENROUTER_API_KEY",
)


class SecretRedactingFilter(logging.Filter):
    """Redacts known API keys and bearer tokens from log records."""

    def __init__(self, extra_secrets: Iterable[str] = ()) -> None:
        super().__init__()
        self._extra_secrets = [s for s in extra_secrets if s]

    def _redact(self, text: str) -> str:
        for key in _SECRET_ENV_KEYS:
            val = os.environ.get(key)
            if val and len(val) > 4:
                text = text.replace(val, f"[REDACTED:{key}]")
        for secret in self._extra_secrets:
            if len(secret) > 4:
                text = text.replace(secret, "[REDACTED]")
        text = re.sub(r"(?i)(bearer\s+)[A-Za-z0-9._\-]+", r"\1[REDACTED]", text)
        text = re.sub(r"AIza[0-9A-Za-z\-_]{20,}", "[REDACTED:GEMINI_KEY]", text)
        return text

    def filter(self, record: logging.LogRecord) -> bool:
        if isinstance(record.msg, str):
            record.msg = self._redact(record.msg)
        if record.args:
            if isinstance(record.args, dict):
                record.args = {
                    k: self._redact(v) if isinstance(v, str) else v
                    for k, v in record.args.items()
                }
            elif isinstance(record.args, tuple):
                record.args = tuple(
                    self._redact(a) if isinstance(a, str) else a for a in record.args
                )
        return True


def get_logger(name: str, level: int = logging.INFO) -> logging.Logger:
    """Return a logger configured with secret redaction."""
    logger = logging.getLogger(name)
    if not logger.handlers:
        handler = logging.StreamHandler()
        formatter = logging.Formatter(
            "%(asctime)s [%(levelname)s] %(name)s: %(message)s"
        )
        handler.setFormatter(formatter)
        handler.addFilter(SecretRedactingFilter())
        logger.addHandler(handler)
    logger.setLevel(level)
    return logger
