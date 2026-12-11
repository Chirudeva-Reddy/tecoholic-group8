"""Money at stake from a disruption: B/L demurrage and customer-contract penalties."""

from dataclasses import dataclass
from datetime import date
from math import isfinite
from typing import Literal


INCOTERMS_2020 = frozenset(
    {"EXW", "FCA", "FAS", "FOB", "CFR", "CIF", "CPT", "CIP", "DAP", "DPU", "DDP"}
)
# Seller bears destination port costs under DPU and DDP. Under DAP it depends on
# where delivery is named and who caused the delay, so a human decides.
SELLER_PAYS_DESTINATION = frozenset({"DPU", "DDP"})
NEEDS_REVIEW = frozenset({"DAP"})

Payer = Literal["buyer", "seller", "review"]


@dataclass(frozen=True)
class BillOfLading:
    bl_number: str
    incoterm: str
    containers: int
    free_time_days: int
    demurrage_aed_per_container_day: float


@dataclass(frozen=True)
class CustomerContract:
    contract_value_aed: float
    required_delivery: date
    grace_days: int
    penalty_rate_per_day: float
    penalty_cap_rate: float
    force_majeure_events: tuple[str, ...] = ()


@dataclass(frozen=True)
class Exposure:
    port_days: int
    demurrage_days: int
    demurrage_aed: float
    destination_charges_payer: Payer
    late_days: int
    penalty_aed: float
    force_majeure_review: bool
    importer_exposure_aed: float


def _whole(name: str, value: object, minimum: int = 0) -> int:
    if isinstance(value, bool) or not isinstance(value, int) or value < minimum:
        raise ValueError(f"{name} must be a whole number >= {minimum}")
    return value


def _rate(name: str, value: object, maximum: float | None = None) -> float:
    if (
        isinstance(value, bool)
        or not isinstance(value, int | float)
        or not isfinite(value)
        or value < 0
    ):
        raise ValueError(f"{name} must be a finite, non-negative number")
    if maximum is not None and value > maximum:
        raise ValueError(f"{name} must be at most {maximum}")
    return float(value)


def destination_charges_payer(incoterm: str) -> Payer:
    term = incoterm.strip().upper()
    if term not in INCOTERMS_2020:
        raise ValueError(f"unknown Incoterm {incoterm!r}")
    if term in SELLER_PAYS_DESTINATION:
        return "seller"
    return "review" if term in NEEDS_REVIEW else "buyer"


def calculate_exposure(
    bl: BillOfLading,
    contract: CustomerContract,
    port_arrival: date,
    port_exit: date,
    delivered: date,
    disruption_cause: str,
) -> Exposure:
    """Exposure for the Dubai importer: inbound B/L charges plus outbound contract penalty."""
    containers = _whole("containers", bl.containers, minimum=1)
    free_time = _whole("free_time_days", bl.free_time_days)
    rate = _rate("demurrage_aed_per_container_day", bl.demurrage_aed_per_container_day)
    value = _rate("contract_value_aed", contract.contract_value_aed)
    grace = _whole("grace_days", contract.grace_days)
    penalty_rate = _rate(
        "penalty_rate_per_day", contract.penalty_rate_per_day, maximum=1
    )
    cap = _rate("penalty_cap_rate", contract.penalty_cap_rate, maximum=1)
    if not port_arrival <= port_exit <= delivered:
        raise ValueError("dates must satisfy port_arrival <= port_exit <= delivered")
    payer = destination_charges_payer(bl.incoterm)

    port_days = (port_exit - port_arrival).days
    demurrage_days = max(0, port_days - free_time)
    demurrage = demurrage_days * containers * rate
    late_days = max(0, (delivered - contract.required_delivery).days - grace)
    penalty = min(late_days * penalty_rate, cap) * value
    cause = disruption_cause.strip().casefold()
    force_majeure = bool(cause) and cause in {
        event.strip().casefold() for event in contract.force_majeure_events
    }

    # Worst case for the importer: the penalty stays even under force majeure and
    # "review" demurrage counts, because waiving either is a human decision.
    importer = penalty + (demurrage if payer != "seller" else 0.0)
    return Exposure(
        port_days=port_days,
        demurrage_days=demurrage_days,
        demurrage_aed=round(demurrage, 2),
        destination_charges_payer=payer,
        late_days=late_days,
        penalty_aed=round(penalty, 2),
        force_majeure_review=force_majeure,
        importer_exposure_aed=round(importer, 2),
    )
