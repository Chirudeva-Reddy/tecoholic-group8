"""Serve the Masar workspace and its synthetic disruption workflow."""

import logging
import json
from collections.abc import Iterator
from datetime import date
from pathlib import Path
from typing import Literal
from uuid import uuid4

from azure.core.exceptions import ClientAuthenticationError
from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import FileResponse, Response, StreamingResponse
from starlette.middleware.base import RequestResponseEndpoint
from typing_extensions import (
    TypedDict,
)  # pydantic rejects typing.TypedDict on Python < 3.12
from fastapi.staticfiles import StaticFiles
from openai import APIError
from opentelemetry.trace import SpanKind, StatusCode, get_current_span
from pydantic import BaseModel, ConfigDict, Field

from supplychain_copilot.agent.respond import answer_disruption
from supplychain_copilot.api.decisions import router as decisions_router
from supplychain_copilot.api.simulation import router as simulation_router
from supplychain_copilot.agent.workflow import (
    UaeContext,
    prepare_disruption_evidence,
    prepare_uae_context,
)
from supplychain_copilot.llm.foundry import (
    FoundryConfigurationError,
    read_foundry_settings,
)
from supplychain_copilot.observability.tracing import trace_operation
from supplychain_copilot.tools.inventory import InventoryRisk
from supplychain_copilot.tools.inventory_data import REPOSITORY_ROOT, load_inventory

app: FastAPI = FastAPI(docs_url=None, redoc_url=None, openapi_url=None)
app.include_router(simulation_router)
app.include_router(decisions_router)
logger: logging.Logger = logging.getLogger(__name__)
DIST: Path = REPOSITORY_ROOT / "web" / "dist"


class ScenarioRequest(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True, allow_inf_nan=False)

    product: str = Field(min_length=1, max_length=80)
    question: str = Field(min_length=1, max_length=2000)
    delay: float = Field(ge=0, le=365)
    safety_stock: float = Field(ge=0, le=1_000_000)


class EvidenceRequest(ScenarioRequest):
    """Optional shipment facts for UAE tariff and port-diversion evidence."""

    cif_value_aed: float | None = Field(default=None, ge=0, le=1_000_000_000)
    remaining_transit_days: float | None = Field(default=None, ge=0, le=365)
    teu: float | None = Field(default=None, ge=0, le=10_000)
    cargo_weight_kg: float | None = Field(default=None, ge=0, le=10_000_000)
    hormuz_closed: bool = False


class PlanRequest(ScenarioRequest):
    language: Literal["en", "ar"]


class ChatTurn(BaseModel):
    role: Literal["user", "assistant"]
    content: str = Field(min_length=1, max_length=2000)


class ChatRequest(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True, allow_inf_nan=False)

    question: str = Field(min_length=1, max_length=2000)
    language: Literal["en", "ar"]
    product: str | None = Field(default=None, min_length=1, max_length=80)
    delay: int | None = Field(default=None, ge=0, le=365)
    safety_stock: float | None = Field(default=None, ge=0, le=1_000_000)
    decision_date: date | None = None
    original_eta: date | None = None
    history: list[ChatTurn] = Field(default_factory=list, max_length=8)


class Product(TypedDict):
    id: str
    name: str


class Passage(TypedDict):
    citation: str
    text: str


class Evidence(TypedDict):
    product: Product
    as_of: str
    stock: float
    daily_demand: float
    inventory: InventoryRisk
    passages: list[Passage]
    suppliers: list[str]
    excluded_passages: int
    uae: UaeContext


@app.get("/api/products")
def products() -> list[Product]:
    return [
        {"id": item.product_id, "name": item.product_name} for item in load_inventory()
    ]


@app.post("/api/evidence")
def evidence(scenario: EvidenceRequest) -> Evidence:
    """Return calculated exposure, screened citations, supplier candidates,
    and UAE tariff, port-diversion, Ramadan and clearance benchmarks."""
    try:
        result = prepare_disruption_evidence(
            question=scenario.question,
            product=scenario.product,
            arrival_delay_days=scenario.delay,
            safety_stock=scenario.safety_stock,
        )
    except LookupError as error:
        raise HTTPException(
            404, "Product was not found in the synthetic inventory."
        ) from error

    item = result.inventory_item
    uae = prepare_uae_context(
        item=item,
        arrival_delay_days=scenario.delay,
        safety_stock=scenario.safety_stock,
        cif_value_aed=scenario.cif_value_aed,
        remaining_transit_days=scenario.remaining_transit_days,
        teu=scenario.teu,
        cargo_weight_kg=scenario.cargo_weight_kg,
        hormuz_closed=scenario.hormuz_closed,
    )
    return {
        "product": {"id": item.product_id, "name": item.product_name},
        "as_of": item.as_of_date.isoformat(),
        "stock": item.quantity,
        "daily_demand": item.average_daily_demand,
        "inventory": result.inventory,
        "passages": [
            {"citation": passage.citation, "text": passage.text}
            for passage in result.policy_passages
        ],
        "suppliers": [supplier.name for supplier in result.supplier_matches],
        "excluded_passages": len(result.rejected_passages),
        "uae": uae,
    }


@app.post("/api/plan")
def plan(scenario: PlanRequest) -> dict[str, str]:
    """Ask the existing Foundry workflow to draft a cited recommendation."""
    language: str = "Arabic" if scenario.language == "ar" else "English"
    try:
        read_foundry_settings()
        answer: str = answer_disruption(
            question=scenario.question,
            product=scenario.product,
            arrival_delay_days=scenario.delay,
            safety_stock=scenario.safety_stock,
            response_language=language,
        )
    except FoundryConfigurationError as error:
        raise HTTPException(
            503,
            "Configure the Microsoft Foundry endpoint and model deployment in .env.",
        ) from error
    except LookupError as error:
        raise HTTPException(
            404, "Product was not found in the synthetic inventory."
        ) from error
    except (APIError, ClientAuthenticationError, RuntimeError, ValueError) as error:
        logger.warning(
            "Foundry plan failed",
            extra={
                "trace_id": f"{get_current_span().get_span_context().trace_id:032x}",
                "error_type": type(error).__name__,
                "upstream_status": getattr(error, "status_code", None),
            },
        )
        raise HTTPException(
            502, "Foundry could not return a verified plan. Check the server logs."
        ) from error
    return {"answer": answer}


def _chat_events(scenario: ChatRequest) -> Iterator[str]:
    with trace_operation("masar.chat.intake", SpanKind.INTERNAL):
        missing = [
            field
            for field, value in (
                ("product", scenario.product),
                ("delay", scenario.delay),
                ("safety_stock", scenario.safety_stock),
                ("decision_date", scenario.decision_date),
                ("original_eta", scenario.original_eta),
            )
            if value is None
        ]
    yield "event: intake\ndata: {}\n\n"
    if missing:
        yield f"event: clarification\ndata: {json.dumps({'missing_inputs': missing})}\n\n"
        return

    if (
        scenario.product is None
        or scenario.delay is None
        or scenario.safety_stock is None
        or scenario.decision_date is None
        or scenario.original_eta is None
    ):
        raise RuntimeError("Chat intake did not validate required facts")
    horizon = (scenario.original_eta - scenario.decision_date).days + scenario.delay
    if horizon < 0:
        yield 'event: clarification\ndata: {"missing_inputs": ["revised_eta"]}\n\n'
        return
    yield "event: planning\ndata: {}\n\n"
    try:
        with trace_operation("masar.chat.plan", SpanKind.INTERNAL):
            answer = answer_disruption(
                question=scenario.question,
                product=scenario.product,
                arrival_delay_days=scenario.delay,
                days_until_arrival=horizon,
                safety_stock=scenario.safety_stock,
                conversation_history=[turn.model_dump() for turn in scenario.history],
                response_language="Arabic" if scenario.language == "ar" else "English",
            )
    except (
        APIError,
        ClientAuthenticationError,
        LookupError,
        RuntimeError,
        ValueError,
    ) as error:
        logger.warning(
            "Chat planning failed", extra={"error_type": type(error).__name__}
        )
        yield 'event: error\ndata: {"detail": "Could not prepare a verified plan."}\n\n'
        return
    yield f"event: answer\ndata: {json.dumps({'answer': answer}, ensure_ascii=False)}\n\n"


@app.post("/api/chat")
def chat(scenario: ChatRequest) -> StreamingResponse:
    """Stream intake, clarification, planning, and final-answer events."""
    return StreamingResponse(
        _chat_events(scenario),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )


@app.middleware("http")
async def log_request(request: Request, call_next: RequestResponseEndpoint) -> Response:
    request_id: str = str(uuid4())
    with trace_operation("masar.http.request", SpanKind.SERVER) as span:
        span.set_attribute("masar.request.id", request_id)
        span.set_attribute("http.request.method", request.method)
        response: Response = await call_next(request)
        route = getattr(request.scope.get("route"), "path", None)
        if route is not None:
            span.set_attribute("http.route", route)
            span.update_name(f"{request.method} {route}")
        span.set_attribute("http.response.status_code", response.status_code)
        if response.status_code >= 500:
            span.set_status(StatusCode.ERROR)
        trace_id = f"{span.get_span_context().trace_id:032x}"
    response.headers["X-Request-ID"] = request_id
    logger.info(
        "Web request",
        extra={
            "request_id": request_id,
            "trace_id": trace_id,
            "route": route,
            "method": request.method,
            "status": response.status_code,
        },
    )
    return response


@app.get("/", include_in_schema=False)
@app.get("/workspace", include_in_schema=False)
def site() -> FileResponse:
    index: Path = DIST / "index.html"
    if not index.is_file():
        raise HTTPException(503, "Build the website with npm run build from web/.")
    return FileResponse(index)


app.mount(
    "/assets", StaticFiles(directory=DIST / "assets", check_dir=False), name="assets"
)
app.mount(
    "/media", StaticFiles(directory=DIST / "media", check_dir=False), name="media"
)
