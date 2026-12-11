"""Typed, deterministic scenario simulation for human review."""

from datetime import date
import os
from typing import Literal

from dotenv import load_dotenv
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, ConfigDict, Field

from supplychain_copilot.guardrails.injection import screen_passages
from supplychain_copilot.guardrails.prompt_shields import shield_passages
from supplychain_copilot.rag.documents import extract_pdf_pages
from supplychain_copilot.rag.retrieval import RetrievedPassage
from supplychain_copilot.tools.contract_impact import (
    BillOfLading,
    CustomerContract,
    Exposure,
    calculate_exposure,
)
from supplychain_copilot.tools.corridors import (
    CorridorResult,
    CorridorScenario,
    compare_corridors,
    load_corridors,
)
from supplychain_copilot.tools.landed_cost import (
    Clearance,
    LandedCost,
    calculate_landed_cost,
)
from supplychain_copilot.tools.working_calendar import load_calendars


router = APIRouter()


class ContractFacts(BaseModel):
    model_config = ConfigDict(allow_inf_nan=False, str_strip_whitespace=True)

    bl_number: str = Field(min_length=1, max_length=100)
    incoterm: str = Field(min_length=3, max_length=3)
    free_time_days: int = Field(ge=0, le=365)
    demurrage_aed_per_container_day: float = Field(ge=0)
    contract_value_aed: float = Field(ge=0)
    required_delivery: date
    grace_days: int = Field(ge=0, le=365)
    penalty_rate_per_day: float = Field(ge=0, le=1)
    penalty_cap_rate: float = Field(ge=0, le=1)
    force_majeure_events: list[str]
    disruption_cause: str = Field(max_length=200)


class SimulationRequest(BaseModel):
    model_config = ConfigDict(allow_inf_nan=False)

    decision_date: date
    original_eta: date
    reported_delay_days: int = Field(ge=0, le=365)
    containers_40ft: int = Field(ge=1, le=10000)
    current_stock: float = Field(ge=0)
    daily_demand: float = Field(gt=0)
    hormuz_closed: bool
    cargo_weight_kg: float | None = Field(ge=0)
    cif_value_aed: float | None = Field(ge=0)
    clearance: Literal["mainland", "free_zone"] | None
    contract: ContractFacts | None


class SimulatedOption(BaseModel):
    corridor: CorridorResult
    contract_exposure: Exposure | None
    landed_cost: LandedCost | None
    missing_inputs: list[str]
    review_reasons: list[str]


class SimulationPassage(BaseModel):
    citation: str
    text: str


class SimulationResponse(BaseModel):
    classification: Literal["synthetic planning estimates"]
    caveats: list[str]
    policy_passages: list[SimulationPassage]
    options: list[SimulatedOption]


def policy_evidence(
    clearance: Literal["mainland", "free_zone"],
) -> list[RetrievedPassage]:
    required_pages = {1} if clearance == "mainland" else {1, 2}
    passages = tuple(
        RetrievedPassage(page.source, page.page_number, page.text, 1.0)
        for page in extract_pdf_pages()
        if page.source == "uae_import_operations_guidance.pdf"
        and page.page_number in required_pages
    )
    safe, _ = screen_passages(passages)
    load_dotenv()
    mode = os.getenv("MASAR_PROMPT_SHIELDS", "local")
    if mode == "azure":
        safe, _ = shield_passages(
            "Review customs duty and import VAT assumptions.", safe
        )
    elif mode != "local":
        raise ValueError("MASAR_PROMPT_SHIELDS must be local or azure")
    if {passage.page_number for passage in safe} != required_pages:
        raise ValueError("Screened policy evidence is unavailable for landed cost")
    return list(safe)


def evaluate_options(
    corridors: list[CorridorResult],
    *,
    containers: int | None,
    cif_value_aed: float | None,
    clearance: Clearance | None,
    contract_facts: ContractFacts | None,
) -> list[SimulatedOption]:
    """Add contract exposure, landed cost, missing facts and review reasons."""
    options = []
    for corridor in corridors:
        missing = list(corridor.missing_inputs)
        review_reasons = []
        exposure = None
        landed = None
        if corridor.available:
            if contract_facts is None:
                missing.append("contract")
            elif containers is None:
                if "containers_40ft" not in missing:
                    missing.append("containers_40ft")
            else:
                facts = contract_facts
                bl = BillOfLading(
                    facts.bl_number,
                    facts.incoterm,
                    containers,
                    facts.free_time_days,
                    facts.demurrage_aed_per_container_day,
                )
                contract = CustomerContract(
                    facts.contract_value_aed,
                    facts.required_delivery,
                    facts.grace_days,
                    facts.penalty_rate_per_day,
                    facts.penalty_cap_rate,
                    tuple(facts.force_majeure_events),
                )
                if not (
                    corridor.port_arrival and corridor.port_exit and corridor.delivered
                ):
                    raise ValueError("Available corridor is missing calculated dates")
                exposure = calculate_exposure(
                    bl,
                    contract,
                    corridor.port_arrival,
                    corridor.port_exit,
                    corridor.delivered,
                    facts.disruption_cause,
                )
                if exposure.destination_charges_payer == "review":
                    review_reasons.append("destination_charges_payer")
                if exposure.force_majeure_review:
                    review_reasons.append("force_majeure")
                if exposure.penalty_aed > 0:
                    review_reasons.append("contract_penalty")
            if corridor.shortage_units is not None and corridor.shortage_units > 0:
                review_reasons.append("inventory_shortage")
            if cif_value_aed is None:
                missing.append("cif_value_aed")
            if clearance is None:
                missing.append("clearance")
            if (
                cif_value_aed is not None
                and clearance is not None
                and corridor.extra_cost_aed is not None
                and exposure is not None
            ):
                landed = calculate_landed_cost(
                    cif_value_aed,
                    clearance,
                    corridor.extra_cost_aed,
                    exposure.demurrage_aed,
                )
        options.append(
            SimulatedOption(
                corridor=corridor,
                contract_exposure=exposure,
                landed_cost=landed,
                missing_inputs=missing,
                review_reasons=review_reasons,
            )
        )
    return options


@router.post("/api/simulate", response_model=SimulationResponse)
def simulate(scenario: SimulationRequest) -> SimulationResponse:
    """Compare corridors and calculate financial exposure only from supplied facts."""
    try:
        policy_passages = (
            policy_evidence(scenario.clearance)
            if scenario.cif_value_aed is not None and scenario.clearance is not None
            else []
        )
        corridors = compare_corridors(
            CorridorScenario(
                decision_date=scenario.decision_date,
                original_eta=scenario.original_eta,
                reported_delay_days=scenario.reported_delay_days,
                containers=scenario.containers_40ft,
                current_stock=scenario.current_stock,
                daily_demand=scenario.daily_demand,
                hormuz_closed=scenario.hormuz_closed,
                cargo_weight_kg=scenario.cargo_weight_kg,
            ),
            load_corridors(),
            load_calendars(),
        )
        options = evaluate_options(
            corridors,
            containers=scenario.containers_40ft,
            cif_value_aed=scenario.cif_value_aed,
            clearance=scenario.clearance,
            contract_facts=scenario.contract,
        )
    except ValueError as error:
        raise HTTPException(422, str(error)) from error
    return SimulationResponse(
        classification="synthetic planning estimates",
        caveats=[
            "Corridor estimates are synthetic and require human approval.",
            "Container counts refer to 40-foot containers; fractional calendar days are rounded up.",
            "Duty and VAT use simplified rates and require customs review; contract liability requires review.",
            "Landed cost excludes contractual penalties and does not determine who pays demurrage.",
            "Contract rates and dates are supplied scenario inputs, not verified contract terms.",
        ],
        policy_passages=[
            SimulationPassage(citation=passage.citation, text=passage.text)
            for passage in policy_passages
        ],
        options=options,
    )
