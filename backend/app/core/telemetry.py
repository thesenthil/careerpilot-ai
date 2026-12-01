"""PII-safe structured logging and x-trace-id propagation."""

import logging
import uuid
from contextvars import ContextVar

import structlog

trace_id_ctx: ContextVar[str] = ContextVar("trace_id", default="")


def get_trace_id() -> str:
    """Return current request trace ID, generating one if absent."""
    current = trace_id_ctx.get()
    if current:
        return current
    generated = str(uuid.uuid4())
    trace_id_ctx.set(generated)
    return generated


def _add_trace_id(
    _logger: object,
    _method_name: str,
    event_dict: structlog.types.EventDict,
) -> structlog.types.EventDict:
    current = trace_id_ctx.get()
    if current:
        event_dict["trace_id"] = current
    return event_dict


def configure_logging(log_level: str = "INFO") -> None:
    """Configure structlog JSON output without PII fields."""
    level = getattr(logging, log_level.upper(), logging.INFO)
    logging.basicConfig(level=level, format="%(message)s")
    structlog.configure(
        processors=[
            structlog.contextvars.merge_contextvars,
            _add_trace_id,
            structlog.processors.add_log_level,
            structlog.processors.TimeStamper(fmt="iso", utc=True),
            structlog.processors.JSONRenderer(),
        ],
        wrapper_class=structlog.make_filtering_bound_logger(level),
        cache_logger_on_first_use=True,
    )


def get_logger(name: str) -> structlog.stdlib.BoundLogger:
    """Return a bound structlog logger."""
    return structlog.get_logger(name)  # type: ignore[no-any-return]
