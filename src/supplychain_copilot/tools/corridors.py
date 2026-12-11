"""Compare Jebel Ali against alternative UAE entry corridors."""

from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from datetime import date, timedelta
import json
from math import ceil, isfinite
from pathlib import Path

from supplychain_copilot.tools.inventory import calculate_inventory_risk
from supplychain_copilot.tools.uae_benchmarks import (
    DEFAULT_PORT_FILE,
    load_port_alternatives,
)
from supplychain_copilot.tools.working_calendar import WorkCalendar, leg_dates


DEFAULT_CORRIDOR_FILE = DEFAULT_PORT_FILE
BASES = ("original_eta", "delayed_eta", "decision_date")
CORRIDOR_IDS = {
    "JEA": "jebel_ali_wait",
    "KHP": "khalifa",
    "KFK": "khor_fakkan",
    "FJR": "fujairah",
    "DWC": "dwc_sea_air",
}


@dataclass(frozen=True)
class Corridor:
    id: str
    name: str
    mode: str
    inside_hormuz: bool
    base: str
    offset_days: int
    dwell_days: int
    clearance_working_days: float
    inland_days: int
    extra_cost_aed_per_container: float
    air_cost_aed_per_kg: float = 0


@dataclass(frozen=True)
class CorridorScenario:
    decision_date: date
    original_eta: date
    reported_delay_days: int
    containers: int | None
    current_stock: float
    daily_demand: float
    hormuz_closed: bool = False
    cargo_weight_kg: float | None = None
    safety_stock: float = 0


@dataclass(frozen=True)
class CorridorResult:
    corridor_id: str
    name: str
    available: bool
    unavailable_reason: str | None = None
    port_arrival: date | None = None
    port_exit: date | None = None
    delivered: date | None = None
    extra_cost_aed: float | None = None
    shortage_days: float | None = None
    shortage_units: float | None = None
    missing_inputs: tuple[str, ...] = ()


def _whole(name: str, value: object, minimum: int | None = 0) -> int:
    if (
        isinstance(value, bool)
        or not isinstance(value, int)
        or (minimum is not None and value < minimum)
    ):
        bound = "" if minimum is None else f" >= {minimum}"
        raise ValueError(f"{name} must be a whole number{bound}")
    return value


def _amount(name: str, value: object) -> float:
    if (
        isinstance(value, bool)
        or not isinstance(value, int | float)
        or not isfinite(value)
        or value < 0
    ):
        raise ValueError(f"{name} must be a finite, non-negative number")
    return float(value)


def _flag(name: str, value: object) -> bool:
    if not isinstance(value, bool):
        raise ValueError(f"{name} must be true or false")
    return value


def load_corridors(path: str | Path = DEFAULT_CORRIDOR_FILE) -> tuple[Corridor, ...]:
    source = Path(path)
    if source.suffix == ".csv":
        alternatives = load_port_alternatives(source)
        unknown = [
            option.option_id
            for option in alternatives
            if option.option_id not in CORRIDOR_IDS
        ]
        if unknown:
            raise ValueError(f"{source}: unknown corridor options {unknown}")
        return tuple(
            Corridor(
                id=CORRIDOR_IDS[option.option_id],
                name=option.name,
                mode=option.mode,
                inside_hormuz=option.inside_strait_of_hormuz,
                base="delayed_eta" if option.option_id == "JEA" else "original_eta",
                offset_days=ceil(option.extra_transit_days),
                dwell_days=ceil(option.port_dwell_days),
                clearance_working_days=1,
                inland_days=ceil(option.inland_transfer_days),
                extra_cost_aed_per_container=option.extra_cost_aed_per_teu * 2,
                air_cost_aed_per_kg=option.air_cost_aed_per_kg,
            )
            for option in alternatives
        )
    try:
        entries = json.loads(source.read_text(encoding="utf-8"))["corridors"]
        corridors = tuple(
            Corridor(
                id=str(entry["id"]),
                name=str(entry["name"]),
                mode=str(entry["mode"]),
                inside_hormuz=_flag("inside_hormuz", entry["inside_hormuz"]),
                base=str(entry["base"]),
                offset_days=_whole("offset_days", entry["offset_days"], minimum=None),
                dwell_days=_whole("dwell_days", entry["dwell_days"]),
                clearance_working_days=_amount(
                    "clearance_working_days", entry["clearance_working_days"]
                ),
                inland_days=_whole("inland_days", entry["inland_days"]),
                extra_cost_aed_per_container=_amount(
                    "extra_cost_aed_per_container",
                    entry["extra_cost_aed_per_container"],
                ),
            )
            for entry in entries
        )
    except (OSError, KeyError, TypeError, ValueError) as error:
        raise ValueError(
            f"{source}: corridor file is missing or malformed ({error})"
        ) from error
    if bad := [corridor.id for corridor in corridors if corridor.base not in BASES]:
        raise ValueError(f"{source}: unknown base for corridors {bad}")
    return corridors


def _validate(scenario: CorridorScenario) -> None:
    _whole("reported_delay_days", scenario.reported_delay_days)
    if scenario.containers is not None:
        _whole("containers", scenario.containers, minimum=1)
    _amount("current_stock", scenario.current_stock)
    if _amount("daily_demand", scenario.daily_demand) == 0:
        raise ValueError("daily_demand must be greater than zero")
    if scenario.cargo_weight_kg is not None:
        _amount("cargo_weight_kg", scenario.cargo_weight_kg)


def compare_corridors(
    scenario: CorridorScenario,
    corridors: Sequence[Corridor],
    calendars: Mapping[str, WorkCalendar],
) -> list[CorridorResult]:
    """Available corridors first, ranked by shortage days then extra cost."""
    _validate(scenario)
    bases = {
        "original_eta": scenario.original_eta,
        "delayed_eta": scenario.original_eta
        + timedelta(days=scenario.reported_delay_days),
        "decision_date": scenario.decision_date,
    }
    results = []
    for corridor in corridors:
        if scenario.hormuz_closed and corridor.inside_hormuz:
            results.append(
                CorridorResult(
                    corridor.id,
                    corridor.name,
                    False,
                    "inside the Strait of Hormuz, which is closed",
                )
            )
            continue
        # A vessel cannot reach port before the decision is taken.
        arrival = max(
            bases[corridor.base] + timedelta(days=corridor.offset_days),
            scenario.decision_date,
        )
        _, port_exit, delivered = leg_dates(
            arrival,
            [
                (corridor.dwell_days, None),
                (corridor.clearance_working_days, "UAE"),
                (corridor.inland_days, None),
            ],
            calendars,
        )
        risk = calculate_inventory_risk(
            current_stock=scenario.current_stock,
            daily_demand=scenario.daily_demand,
            arrival_delay_days=(delivered - scenario.decision_date).days,
            safety_stock=scenario.safety_stock,
        )
        missing = []
        if corridor.extra_cost_aed_per_container and scenario.containers is None:
            missing.append("containers_40ft")
        if corridor.air_cost_aed_per_kg and scenario.cargo_weight_kg is None:
            missing.append("cargo_weight_kg")
        results.append(
            CorridorResult(
                corridor_id=corridor.id,
                name=corridor.name,
                available=True,
                port_arrival=arrival,
                port_exit=port_exit,
                delivered=delivered,
                extra_cost_aed=(
                    None
                    if missing
                    else round(
                        corridor.extra_cost_aed_per_container
                        * (scenario.containers or 0)
                        + corridor.air_cost_aed_per_kg
                        * (scenario.cargo_weight_kg or 0),
                        2,
                    )
                ),
                shortage_days=risk.shortage_units / scenario.daily_demand,
                shortage_units=risk.shortage_units,
                missing_inputs=tuple(missing),
            )
        )
    return sorted(
        results,
        key=lambda result: (
            not result.available,
            result.shortage_days or 0.0,
            result.extra_cost_aed
            if result.extra_cost_aed is not None
            else float("inf"),
        ),
    )
