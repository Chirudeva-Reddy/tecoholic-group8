"""Decision records: one immutable snapshot, its current plan, and human reviews."""

import logging
import os
import sqlite3
from collections.abc import Iterator
from contextlib import contextmanager
from datetime import UTC, date, datetime, timedelta
from pathlib import Path
from typing import Literal
from uuid import UUID, uuid4

import httpx
from azure.core.exceptions import ClientAuthenticationError
from fastapi import APIRouter, HTTPException, Response
from openai import APIError
from opentelemetry.trace import SpanKind
from pydantic import BaseModel, ConfigDict, Field

from supplychain_copilot.agent.planner import PlanDraft, PlannedStep, draft_plan
from supplychain_copilot.agent.workflow import prepare_disruption_evidence
from supplychain_copilot.api.brief import Language, render_brief
from supplychain_copilot.api.simulation import (
    ContractFacts,
    SimulatedOption,
    SimulationPassage,
    evaluate_options,
    policy_evidence,
)
from supplychain_copilot.llm.foundry import (
    FoundryConfigurationError,
    read_foundry_settings,
)
from supplychain_copilot.observability.tracing import trace_operation
from supplychain_copilot.tools.corridors import (
    CorridorScenario,
    compare_corridors,
    load_corridors,
)
from supplychain_copilot.tools.inventory import InventoryRisk
from supplychain_copilot.tools.inventory_data import REPOSITORY_ROOT
from supplychain_copilot.tools.landed_cost import Clearance
from supplychain_copilot.tools.working_calendar import load_calendars

router = APIRouter(prefix="/api/decisions")
logger = logging.getLogger(__name__)

ASSUMPTIONS = (
    (
        "Inventory, suppliers, routes, transit times and route costs are synthetic planning data.",
        "بيانات المخزون والمورّدين والمسارات ومدد العبور وتكاليف المسارات بيانات تخطيط اصطناعية.",
    ),
    (
        "Dates count whole days, rounded up, and add one UAE working day for clearance.",
        "تُحسب التواريخ بأيام كاملة مقرّبة إلى الأعلى، مع إضافة يوم عمل إماراتي واحد للتخليص.",
    ),
    (
        "Stock is as of the inventory date, not adjusted to the decision date. Shortages include the safety stock and assume constant daily demand.",
        "المخزون كما هو في تاريخ بيانات المخزون ولم يُعدّل حسب تاريخ القرار. يشمل العجز مخزون الأمان ويفترض طلبًا يوميًا ثابتًا.",
    ),
    (
        "Duty and VAT use simplified standard rates and need customs review.",
        "تستخدم الرسوم الجمركية وضريبة القيمة المضافة نسبًا قياسية مبسّطة وتحتاج إلى مراجعة جمركية.",
    ),
    (
        "Contract figures use the terms the planner entered. Liability and force majeure need legal review.",
        "تعتمد أرقام العقد على الشروط التي أدخلها المخطّط. تحتاج المسؤولية والقوة القاهرة إلى مراجعة قانونية.",
    ),
)


class DecisionFacts(BaseModel):
    """What the planner submitted. Optional facts stay missing when not given."""

    model_config = ConfigDict(
        str_strip_whitespace=True, allow_inf_nan=False, extra="forbid", frozen=True
    )

    question: str = Field(min_length=1, max_length=2000)
    product: str = Field(min_length=1, max_length=80)
    decision_date: date
    original_eta: date
    reported_delay_days: int = Field(ge=0, le=365)
    safety_stock: float = Field(ge=0, le=1_000_000)
    hormuz_closed: bool
    containers_40ft: int | None = Field(default=None, ge=1, le=10_000)
    cargo_weight_kg: float | None = Field(default=None, ge=0, le=10_000_000)
    cif_value_aed: float | None = Field(default=None, ge=0, le=1_000_000_000)
    clearance: Clearance | None = None
    contract: ContractFacts | None = None


class ProductName(BaseModel):
    """A synthetic inventory product."""

    id: str
    name: str


class Bilingual(BaseModel):
    """The same text in English and Arabic."""

    en: str
    ar: str


class DecisionSnapshot(BaseModel):
    """Everything calculated and retrieved for one scenario. Never updated."""

    model_config = ConfigDict(frozen=True)

    id: UUID
    created_at: datetime
    classification: Literal["synthetic planning estimates"]
    facts: DecisionFacts
    product: ProductName
    inventory_as_of: date
    current_stock: float
    daily_demand: float
    revised_eta: date
    days_until_revised_eta: int
    inventory: InventoryRisk
    options: list[SimulatedOption]
    passages: list[SimulationPassage]
    excluded_passages: int
    suppliers: list[str]
    missing_inputs: list[str]
    escalation_reasons: list[str]
    assumptions: list[Bilingual]


class Recommendation(PlannedStep):
    """A recommendation whose ID belongs to exactly one plan."""

    id: str


class Plan(BaseModel):
    """One Foundry draft for a snapshot. A new draft gets new IDs."""

    id: UUID
    language: Language
    created_at: datetime
    summary: str
    recommendations: list[Recommendation]


class ReviewRequest(BaseModel):
    """The planner's decision on one recommendation."""

    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")

    decision: Literal["approve", "hold", "escalate"]
    reason: str = Field(default="", max_length=500)


class Review(ReviewRequest):
    """A recorded decision. It approves a recommendation and executes nothing."""

    decided_at: datetime


class DecisionRecord(BaseModel):
    """A snapshot with its current plan and that plan's reviews by recommendation ID."""

    snapshot: DecisionSnapshot
    plan: Plan | None
    reviews: dict[str, Review]


class PlanLanguage(BaseModel):
    """Language for the drafted recommendations."""

    model_config = ConfigDict(extra="forbid")

    language: Language


@contextmanager
def _database() -> Iterator[sqlite3.Connection]:
    """Open the local decision store in one write-locked transaction.

    shortcut: one SQLite file on one host, with no sign-in or retention policy;
    move to a managed Azure database before running more than one replica.
    """
    path = Path(
        os.getenv("MASAR_DECISIONS_DB") or REPOSITORY_ROOT / ".masar/decisions.db"
    )
    path.parent.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(path, timeout=10, isolation_level=None)
    try:
        connection.execute("BEGIN IMMEDIATE")
        connection.execute(
            "CREATE TABLE IF NOT EXISTS decisions "
            "(id TEXT PRIMARY KEY, snapshot TEXT NOT NULL, plan TEXT)"
        )
        connection.execute(
            "CREATE TABLE IF NOT EXISTS reviews (recommendation_id TEXT PRIMARY KEY, "
            "decision_id TEXT NOT NULL REFERENCES decisions(id), review TEXT NOT NULL)"
        )
        yield connection
        connection.execute("COMMIT")
    finally:
        # Closing an uncommitted connection rolls the transaction back.
        connection.close()


def _read(connection: sqlite3.Connection, decision_id: UUID) -> DecisionRecord:
    row = connection.execute(
        "SELECT snapshot, plan FROM decisions WHERE id = ?", (str(decision_id),)
    ).fetchone()
    if row is None:
        raise HTTPException(404, "Decision was not found.")
    plan = Plan.model_validate_json(row[1]) if row[1] else None
    # Reviews of a replaced draft keep their rows but never join the new plan.
    current = {step.id for step in plan.recommendations} if plan else set()
    reviews = connection.execute(
        "SELECT recommendation_id, review FROM reviews WHERE decision_id = ?",
        (str(decision_id),),
    ).fetchall()
    return DecisionRecord(
        snapshot=DecisionSnapshot.model_validate_json(row[0]),
        plan=plan,
        reviews={
            key: Review.model_validate_json(review)
            for key, review in reviews
            if key in current
        },
    )


def build_snapshot(facts: DecisionFacts) -> DecisionSnapshot:
    """Run every deterministic tool and the screened retrieval once."""
    revised_eta = facts.original_eta + timedelta(days=facts.reported_delay_days)
    horizon = (revised_eta - facts.decision_date).days
    if horizon < 0:
        raise HTTPException(422, {"missing_inputs": ["revised_eta"]})
    evidence = prepare_disruption_evidence(
        question=facts.question,
        product=facts.product,
        arrival_delay_days=horizon,
        safety_stock=facts.safety_stock,
    )
    item = evidence.inventory_item
    options = evaluate_options(
        compare_corridors(
            CorridorScenario(
                decision_date=facts.decision_date,
                original_eta=facts.original_eta,
                reported_delay_days=facts.reported_delay_days,
                containers=facts.containers_40ft,
                current_stock=item.quantity,
                daily_demand=item.average_daily_demand,
                hormuz_closed=facts.hormuz_closed,
                cargo_weight_kg=facts.cargo_weight_kg,
                safety_stock=facts.safety_stock,
            ),
            load_corridors(),
            load_calendars(),
        ),
        containers=facts.containers_40ft,
        cif_value_aed=facts.cif_value_aed,
        clearance=facts.clearance,
        contract_facts=facts.contract,
    )
    passages = (
        policy_evidence(facts.clearance)
        if facts.cif_value_aed is not None and facts.clearance is not None
        else []
    )
    # A full policy page already contains any retrieved chunk of the same page.
    full_pages = {passage.citation for passage in passages}
    passages += [p for p in evidence.policy_passages if p.citation not in full_pages]

    reasons = []
    if evidence.inventory.shortage_units > 0:
        reasons.append("inventory_shortage")
    if not passages:
        reasons.append("no_policy_evidence")
    if evidence.rejected_passages:
        reasons.append("excluded_passages")
    reasons += [reason for option in options for reason in option.review_reasons]
    return DecisionSnapshot(
        id=uuid4(),
        created_at=datetime.now(UTC),
        classification="synthetic planning estimates",
        facts=facts,
        product=ProductName(id=item.product_id, name=item.product_name),
        inventory_as_of=item.as_of_date,
        current_stock=item.quantity,
        daily_demand=item.average_daily_demand,
        revised_eta=revised_eta,
        days_until_revised_eta=horizon,
        inventory=evidence.inventory,
        options=options,
        passages=[
            SimulationPassage(citation=p.citation, text=p.text) for p in passages
        ],
        excluded_passages=len(evidence.rejected_passages),
        suppliers=[supplier.name for supplier in evidence.supplier_matches],
        missing_inputs=list(
            dict.fromkeys(name for option in options for name in option.missing_inputs)
        ),
        escalation_reasons=list(dict.fromkeys(reasons)),
        assumptions=[Bilingual(en=en, ar=ar) for en, ar in ASSUMPTIONS],
    )


@router.post("", status_code=201)
def create_decision(facts: DecisionFacts) -> DecisionRecord:
    """Analyze a scenario and store its snapshot."""
    try:
        with trace_operation("masar.decision.snapshot", SpanKind.INTERNAL):
            snapshot = build_snapshot(facts)
    except LookupError as error:
        raise HTTPException(
            404, "Product was not found in the synthetic inventory."
        ) from error
    except (ValueError, OverflowError) as error:
        raise HTTPException(422, str(error)) from error
    except (
        APIError,
        ClientAuthenticationError,
        httpx.HTTPError,
        RuntimeError,
    ) as error:
        logger.warning(
            "Decision evidence failed", extra={"error_type": type(error).__name__}
        )
        raise HTTPException(502, "Azure could not return screened evidence.") from error
    with _database() as connection:
        connection.execute(
            "INSERT INTO decisions (id, snapshot) VALUES (?, ?)",
            (str(snapshot.id), snapshot.model_dump_json()),
        )
    return DecisionRecord(snapshot=snapshot, plan=None, reviews={})


@router.get("/{decision_id}")
def get_decision(decision_id: UUID) -> DecisionRecord:
    """Return the stored record, so a reload shows the same analysis and reviews."""
    with _database() as connection:
        return _read(connection, decision_id)


@router.post("/{decision_id}/plan")
def create_plan(decision_id: UUID, request: PlanLanguage) -> DecisionRecord:
    """Draft recommendations from the stored snapshot, replacing any earlier draft."""
    snapshot = get_decision(decision_id).snapshot
    if not snapshot.passages:
        raise HTTPException(409, "No screened evidence supports a cited plan.")
    try:
        read_foundry_settings()
        with trace_operation("masar.decision.plan", SpanKind.INTERNAL):
            draft: PlanDraft = draft_plan(
                snapshot.model_dump(mode="json"),
                "Arabic" if request.language == "ar" else "English",
            )
    except FoundryConfigurationError as error:
        raise HTTPException(
            503,
            "Configure the Microsoft Foundry endpoint and model deployment in .env.",
        ) from error
    except (APIError, ClientAuthenticationError, RuntimeError) as error:
        logger.warning(
            "Decision plan failed", extra={"error_type": type(error).__name__}
        )
        raise HTTPException(
            502, "Foundry could not return a verified plan. Check the server logs."
        ) from error
    plan_id = uuid4()
    plan = Plan(
        id=plan_id,
        language=request.language,
        created_at=datetime.now(UTC),
        summary=draft.summary,
        recommendations=[
            Recommendation(id=f"{plan_id}-{rank}", **step.model_dump())
            for rank, step in enumerate(draft.recommendations, 1)
        ],
    )
    with _database() as connection:
        connection.execute(
            "UPDATE decisions SET plan = ? WHERE id = ?",
            (plan.model_dump_json(), str(decision_id)),
        )
        return _read(connection, decision_id)


@router.put("/{decision_id}/reviews/{recommendation_id}")
def review_recommendation(
    decision_id: UUID, recommendation_id: str, request: ReviewRequest
) -> DecisionRecord:
    """Record a decision against the current plan. Nothing is sent or executed."""
    review = Review(**request.model_dump(), decided_at=datetime.now(UTC))
    with _database() as connection:
        plan = _read(connection, decision_id).plan
        if plan is None or recommendation_id not in {
            step.id for step in plan.recommendations
        }:
            raise HTTPException(409, "This recommendation is not in the current plan.")
        connection.execute(
            "INSERT OR REPLACE INTO reviews VALUES (?, ?, ?)",
            (recommendation_id, str(decision_id), review.model_dump_json()),
        )
        return _read(connection, decision_id)


@router.get("/{decision_id}/brief.pdf")
def decision_brief(
    decision_id: UUID, language: Language, plan_id: UUID | None = None
) -> Response:
    """Export the stored record. Refuse if the caller is looking at another draft."""
    record = get_decision(decision_id)
    if plan_id != (record.plan.id if record.plan else None):
        raise HTTPException(409, "The plan changed. Reload the decision, then export.")
    with trace_operation("masar.decision.export", SpanKind.INTERNAL):
        content = render_brief(record, language)
    name = f"masar-decision-{str(decision_id)[:8]}-{language}.pdf"
    return Response(
        content,
        media_type="application/pdf",
        headers={
            "Content-Disposition": f'attachment; filename="{name}"',
            "Cache-Control": "no-store",
        },
    )
