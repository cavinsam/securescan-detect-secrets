"""Structured JSON logging with secret-redaction filter.

Architecture.md §16:
- Structured JSON logs (timestamp, level, correlation_id, user_id, route, duration).
- Redaction filter strips sensitive values BEFORE any handler emits the record.

Two redaction strategies (user approval 2026-10-26 + 2026-10-28):
  1. Key-name redaction: fields whose key matches a sensitive-key pattern are replaced
     with "[REDACTED]" regardless of their value.
  2. Value-pattern redaction: values matching secret patterns (tokens, PEM keys, …)
     are replaced with "[REDACTED]" even when the key name is innocent.

Processor order (correct):
  TimeStamper → StackInfoRenderer → format_exc_info → _secret_redaction_processor
  (redaction runs AFTER exceptions are formatted so stack-trace strings are also scanned)

Recursion: dicts, lists, and nested structures are all traversed.
Never log raw secrets (SEC-1, Agents.md §17 rule 4).
"""

from __future__ import annotations

import logging
import re
import sys
from collections.abc import MutableMapping, MutableSequence
from typing import Any

import structlog

# ── Sensitive key-name patterns ───────────────────────────────────────────────
# Any log-event field whose key matches (case-insensitive) is redacted.
_SENSITIVE_KEY_RE = re.compile(
    r"(password|passwd|secret|token|api[_\-]?key|apikey|"
    r"authorization|auth|jwt|fingerprint[_\-]?key|vault[_\-]?key|"
    r"private[_\-]?key|credential|access[_\-]?key|refresh[_\-]?token|"
    r"session[_\-]?key|signing[_\-]?key|encryption[_\-]?key|"
    r"master[_\-]?key|hmac[_\-]?key|smtp[_\-]?password|webhook[_\-]?secret)",
    re.IGNORECASE,
)

# ── Secret value patterns ─────────────────────────────────────────────────────
# Values that look like secrets even when the key name is innocuous.
_SECRET_VALUE_PATTERNS: list[re.Pattern[str]] = [
    # GitHub tokens (PAT, fine-grained, server-to-server); allows "_" for synthetic tokens
    re.compile(r"gh[pousr]_[A-Za-z0-9_]{36,}", re.ASCII),
    # AWS access key IDs
    re.compile(r"AKIA[0-9A-Z]{16}", re.ASCII),
    # Stripe live/test secret keys
    re.compile(r"sk_(live|test)_[A-Za-z0-9_]{24,}", re.ASCII),
    # JWT (three base64url segments separated by dots)
    re.compile(
        r"eyJ[A-Za-z0-9_\-]+\.[A-Za-z0-9_\-]+\.[A-Za-z0-9_\-]+",
        re.ASCII,
    ),
    # PEM private keys (RSA, EC, DSA, OpenSSH)
    re.compile(
        r"-----BEGIN (?:RSA |EC |DSA |OPENSSH |)PRIVATE KEY-----",
        re.ASCII,
    ),
    # Generic Bearer / token= header values ≥ 32 chars
    re.compile(
        r"(?:Bearer|token=|api_key=|apikey=)\s*[A-Za-z0-9+/=_\-]{32,}",
        re.IGNORECASE,
    ),
]

_REDACTED = "[REDACTED]"


def _redact_value(value: Any) -> Any:  # noqa: ANN401
    """Replace secret patterns in string values with [REDACTED]."""
    if not isinstance(value, str):
        return value
    for pattern in _SECRET_VALUE_PATTERNS:
        if pattern.search(value):
            value = pattern.sub(_REDACTED, value)
    return value


def _redact_node(node: Any) -> Any:  # noqa: ANN401
    """Recursively redact a node that may be a dict, list, or scalar."""
    if isinstance(node, MutableMapping):
        return _redact_dict(node)
    if isinstance(node, list | MutableSequence):
        return _redact_list(node)
    return _redact_value(node)


def _redact_list(lst: list[Any]) -> list[Any]:
    """Recurse into a list and redact each element."""
    for i, item in enumerate(lst):
        lst[i] = _redact_node(item)
    return lst


def _redact_dict(d: MutableMapping[str, Any]) -> MutableMapping[str, Any]:
    """Recursively redact sensitive keys and secret-looking values in a dict."""
    for key in list(d.keys()):
        if _SENSITIVE_KEY_RE.search(key):
            d[key] = _REDACTED
        else:
            d[key] = _redact_node(d[key])
    return d


def _secret_redaction_processor(
    _logger: Any,  # noqa: ANN401
    _method: str,
    event_dict: MutableMapping[str, Any],
) -> MutableMapping[str, Any]:
    """structlog processor: redact secrets from the event dict before rendering.

    MUST be placed AFTER StackInfoRenderer and format_exc_info in the chain
    so that formatted exception strings are also scanned.
    """
    return _redact_dict(event_dict)


def configure_logging(log_level: str = "INFO", *, json_logs: bool = True) -> None:
    """Configure structlog for the application.

    Call once at app startup (main.py lifespan).

    Processor order (important — redaction is last before renderer):
      merge_contextvars → add_logger_name → add_log_level → TimeStamper
      → StackInfoRenderer → format_exc_info → _secret_redaction_processor
      → wrap_for_formatter / renderer

    Args:
        log_level: stdlib log level string (DEBUG, INFO, WARNING, ERROR).
        json_logs: True = emit JSON (production); False = console-friendly (dev).
    """
    shared_processors: list[Any] = [
        structlog.contextvars.merge_contextvars,
        structlog.stdlib.add_logger_name,
        structlog.stdlib.add_log_level,
        structlog.processors.TimeStamper(fmt="iso", utc=True),
        structlog.processors.StackInfoRenderer(),
        structlog.processors.ExceptionRenderer(),  # formats exc_info into event_dict
        _secret_redaction_processor,  # redact AFTER exception formatting
    ]

    if json_logs:
        renderer: Any = structlog.processors.JSONRenderer()
    else:
        renderer = structlog.dev.ConsoleRenderer(colors=True)

    structlog.configure(
        processors=[
            *shared_processors,
            structlog.stdlib.ProcessorFormatter.wrap_for_formatter,
        ],
        wrapper_class=structlog.stdlib.BoundLogger,
        context_class=dict,
        logger_factory=structlog.stdlib.LoggerFactory(),
        cache_logger_on_first_use=True,
    )

    formatter = structlog.stdlib.ProcessorFormatter(
        processors=[
            structlog.stdlib.ProcessorFormatter.remove_processors_meta,
            renderer,
        ],
        foreign_pre_chain=shared_processors,
    )

    handler = logging.StreamHandler(sys.stdout)
    handler.setFormatter(formatter)

    root_logger = logging.getLogger()
    root_logger.handlers = [handler]
    root_logger.setLevel(getattr(logging, log_level.upper(), logging.INFO))


def get_logger(name: str | None = None) -> structlog.stdlib.BoundLogger:
    """Return a bound structlog logger.

    Args:
        name: optional logger name (defaults to calling module).
    """
    return structlog.get_logger(name)  # type: ignore[return-value]
