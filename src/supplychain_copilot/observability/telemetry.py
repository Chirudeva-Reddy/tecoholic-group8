"""Tracing, request correlation and model cost accounting.

With APPLICATIONINSIGHTS_CONNECTION_STRING set, spans and logs go to Azure
Monitor (Application Insights) through OpenTelemetry. Without it, spans are
still created (so tests can inspect them) but nothing is exported.
"""

from __future__ import annotations

import logging
from collections.abc import Iterator
from contextlib import contextmanager
from contextvars import ContextVar
from dataclasses import dataclass

from opentelemetry import trace
from opentelemetry.trace import Span, Status, StatusCode

from supplychain_copilot.config import Settings

logger = logging.getLogger(__name__)
tracer = trace.get_tracer("supplychain_copilot")
request_id_var: ContextVar[str] = ContextVar("request_id", default="-")

_configured = False

# USD per million tokens, from the published list prices. Claude on Microsoft
# Foundry is billed at the first-party rates. Cache writes cost 1.25x input.
MODEL_PRICES_USD_PER_MTOK: dict[str, tuple[float, float, float]] = {
    # deployment prefix: (input, output, cache read)
    "claude-opus-5-5": (4.00, 20.00, 0.20),
    "claude-sonnet-5-5": (2.00, 10.00, 0.10),
    "claude-haiku-5-5": (0.10, 0.50, 0.01),
    "claude-opus-4-8": (5.00, 25.00, 0.50),
}


@dataclass(frozen=True)
class TokenUsage:
    input_tokens: int = 0
    output_tokens: int = 0
    cache_read_tokens: int = 0
    cache_write_tokens: int = 0

    def __add__(self, other: TokenUsage) -> TokenUsage:
        return TokenUsage(
            self.input_tokens + other.input_tokens,
            self.output_tokens + other.output_tokens,
            self.cache_read_tokens + other.cache_read_tokens,
            self.cache_write_tokens + other.cache_write_tokens,
        )


def estimate_cost_usd(deployment: str, usage: TokenUsage) -> float | None:
    """List-price estimate, or None when the deployment's price is unknown."""
    prices = next(
        (p for prefix, p in MODEL_PRICES_USD_PER_MTOK.items() if deployment.startswith(prefix)),
        None,
    )
    if prices is None:
        return None
    input_price, output_price, cache_read_price = prices
    cost = (
        usage.input_tokens * input_price
        + usage.output_tokens * output_price
        + usage.cache_read_tokens * cache_read_price
        + usage.cache_write_tokens * input_price * 1.25
    ) / 1_000_000
    return round(cost, 6)


def configure_telemetry(settings: Settings) -> bool:
    """Send traces and logs to Application Insights when it is configured."""
    global _configured
    logging.basicConfig(level=settings.log_level)
    if _configured or not settings.appinsights_connection_string:
        return _configured
    from azure.monitor.opentelemetry import configure_azure_monitor

    configure_azure_monitor(
        connection_string=settings.appinsights_connection_string.reveal(),
        logger_name="supplychain_copilot",
    )
    _configured = True
    logger.info("Application Insights telemetry enabled")
    return True


@contextmanager
def span(name: str, **attributes: str | int | float | bool | None) -> Iterator[Span]:
    """Start a span tagged with the current request ID; record errors on it."""
    with tracer.start_as_current_span(name) as current:
        current.set_attribute("masar.request_id", request_id_var.get())
        for key, value in attributes.items():
            if value is not None:
                current.set_attribute(key, value)
        try:
            yield current
        except Exception as error:
            current.record_exception(error)
            current.set_status(Status(StatusCode.ERROR, type(error).__name__))
            raise
