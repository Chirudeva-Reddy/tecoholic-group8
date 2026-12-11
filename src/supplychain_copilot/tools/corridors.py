"""Compare Jebel Ali against alternative UAE entry corridors."""

from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from datetime import date, timedelta
import json
from math import isfinite
from pathlib import Path

from supplychain_copilot.tools.inventory import calculate_inventory_risk
from supplychain_copilot.tools.working_calendar import WorkCalendar, leg_dates


REPOSITORY_ROOT = Path(__file__).resolve().parents[3]
DEFAULT_CORRIDOR_FILE = REPOSITORY_ROOT / "data" / "synthetic" / "uae_corridors.json"
BASES = ("original_eta", "delayed_eta", "decision_date")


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


@dataclass(frozen=True)
class CorridorScenario:
    decision_date: date
    original_eta: date
    reported_delay_days: int
    containers: int
    current_stock: float
    daily_demand: float
    hormuz_closed: bool = False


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
    _whole("containers", scenario.containers, minimum=1)
    _amount("current_stock", scenario.current_stock)
    if _amount("daily_demand", scenario.daily_demand) == 0:
        raise ValueError("daily_demand must be greater than zero")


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
        )
        results.append(
            CorridorResult(
                corridor_id=corridor.id,
                name=corridor.name,
                available=True,
                port_arrival=arrival,
                port_exit=port_exit,
                delivered=delivered,
                extra_cost_aed=round(
                    corridor.extra_cost_aed_per_container * scenario.containers, 2
                ),
                shortage_days=risk.shortage_units / scenario.daily_demand,
                shortage_units=risk.shortage_units,
            )
        )
    return sorted(
        results,
        key=lambda result: (
            not result.available,
            result.shortage_days or 0.0,
            result.extra_cost_aed or 0.0,
        ),
    )
