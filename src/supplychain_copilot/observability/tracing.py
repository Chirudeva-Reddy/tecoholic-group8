"""Trace Masar operations with explicitly selected metadata."""

from collections.abc import Iterator
from contextlib import contextmanager
from functools import cache
import os
from threading import Lock

from azure.monitor.opentelemetry.exporter import AzureMonitorTraceExporter
from dotenv import load_dotenv
from opentelemetry.sdk.resources import Resource
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import BatchSpanProcessor
from opentelemetry.trace import Span, SpanKind, StatusCode


_provider_lock = Lock()


@cache
def _trace_provider() -> TracerProvider:
    load_dotenv()
    connection_string = os.getenv("APPLICATIONINSIGHTS_CONNECTION_STRING", "").strip()
    provider = TracerProvider(resource=Resource.create({"service.name": "masar"}))
    if connection_string:
        exporter = AzureMonitorTraceExporter(
            connection_string=connection_string,
            disable_offline_storage=True,
            tracer_provider=provider,
        )
        provider.add_span_processor(BatchSpanProcessor(exporter))
    return provider


@contextmanager
def trace_operation(name: str, kind: SpanKind) -> Iterator[Span]:
    """Create a span without copying exception messages or payloads into telemetry."""
    with _provider_lock:
        tracer = _trace_provider().get_tracer("supplychain_copilot")
    with tracer.start_as_current_span(
        name,
        kind=kind,
        record_exception=False,
        set_status_on_exception=False,
    ) as span:
        try:
            yield span
        except Exception as error:
            span.set_attribute("error.type", type(error).__name__)
            span.set_status(StatusCode.ERROR)
            raise
