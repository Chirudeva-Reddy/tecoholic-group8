"""Serve the Masar workspace and its synthetic disruption workflow."""

import logging
from pathlib import Path
from typing import Literal
from uuid import uuid4

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import FileResponse, Response
from starlette.middleware.base import RequestResponseEndpoint
from typing_extensions import TypedDict  # pydantic rejects typing.TypedDict on Python < 3.12
from fastapi.staticfiles import StaticFiles
from anthropic import APIError as AnthropicAPIError
from openai import APIError
from pydantic import BaseModel, ConfigDict, Field

from supplychain_copilot.agent.respond import answer_disruption
from supplychain_copilot.config import get_settings
from supplychain_copilot.agent.workflow import (
    UaeContext,
    prepare_disruption_evidence,
    prepare_uae_context,
)
from supplychain_copilot.guardrails.injection import screen_passages
from supplychain_copilot.tools.inventory import InventoryRisk
from supplychain_copilot.tools.inventory_data import REPOSITORY_ROOT, load_inventory

app: FastAPI = FastAPI(docs_url=None, redoc_url=None, openapi_url=None)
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
    return [{"id": item.product_id, "name": item.product_name} for item in load_inventory()]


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
        raise HTTPException(404, "Product was not found in the synthetic inventory.") from error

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
    passages, rejected = screen_passages(result.policy_passages)
    return {
        "product": {"id": item.product_id, "name": item.product_name},
        "as_of": item.as_of_date.isoformat(),
        "stock": item.quantity,
        "daily_demand": item.average_daily_demand,
        "inventory": result.inventory,
        "passages": [
            {"citation": passage.citation, "text": passage.text} for passage in passages
        ],
        "suppliers": [supplier.name for supplier in result.supplier_matches],
        "excluded_passages": len(rejected),
        "uae": uae,
    }


@app.post("/api/plan")
def plan(scenario: PlanRequest, request: Request) -> dict[str, str]:
    """Ask the existing Foundry workflow to draft a cited recommendation."""
    if not get_settings().foundry_configured:
        raise HTTPException(503, "Configure the Microsoft Foundry resource and model deployment in .env.")
    language: str = "Arabic" if scenario.language == "ar" else "English"
    try:
        answer: str = answer_disruption(
            question=f"{scenario.question}\n\nWrite the recovery recommendation in {language}.",
            product=scenario.product,
            arrival_delay_days=scenario.delay,
            safety_stock=scenario.safety_stock,
        )
    except LookupError as error:
        raise HTTPException(404, "Product was not found in the synthetic inventory.") from error
    except (APIError, AnthropicAPIError, RuntimeError, ValueError) as error:
        logger.exception("Foundry plan failed", extra={"product_id": scenario.product, "path": request.url.path})
        raise HTTPException(502, "Foundry could not return a verified plan. Check the server logs.") from error
    return {"answer": answer}


@app.middleware("http")
async def log_request(request: Request, call_next: RequestResponseEndpoint) -> Response:
    request_id: str = str(uuid4())
    response: Response = await call_next(request)
    response.headers["X-Request-ID"] = request_id
    logger.info("Web request", extra={
        "request_id": request_id, "path": request.url.path,
        "method": request.method, "status": response.status_code,
    })
    return response


@app.get("/", include_in_schema=False)
@app.get("/workspace", include_in_schema=False)
def site() -> FileResponse:
    index: Path = DIST / "index.html"
    if not index.is_file():
        raise HTTPException(503, "Build the website with npm run build from web/.")
    return FileResponse(index)


app.mount("/assets", StaticFiles(directory=DIST / "assets", check_dir=False), name="assets")
app.mount("/media", StaticFiles(directory=DIST / "media", check_dir=False), name="media")
