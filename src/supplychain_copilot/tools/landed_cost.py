"""Landed cost of an import into Dubai, mainland vs free zone."""

from dataclasses import dataclass
from math import isfinite
from typing import Literal


# General GCC Common Customs Law tariff; HS-specific rates and exemptions are not modelled.
CUSTOMS_DUTY_RATE = 0.05
# UAE Federal Decree-Law No. 8 of 2017 on VAT, standard rate on imports.
VAT_RATE = 0.05

Clearance = Literal["mainland", "free_zone"]


@dataclass(frozen=True)
class LandedCost:
    cif_value_aed: float
    customs_duty_aed: float
    import_vat_aed: float
    extra_logistics_aed: float
    demurrage_aed: float
    total_aed: float


def _amount(name: str, value: float) -> float:
    if (
        isinstance(value, bool)
        or not isinstance(value, int | float)
        or not isfinite(value)
        or value < 0
    ):
        raise ValueError(f"{name} must be a finite, non-negative number")
    return float(value)


def calculate_landed_cost(
    cif_value_aed: float,
    clearance: Clearance,
    extra_logistics_aed: float = 0,
    demurrage_aed: float = 0,
) -> LandedCost:
    """Duty and VAT are due on mainland clearance and suspended while goods stay in JAFZA."""
    cif = _amount("cif_value_aed", cif_value_aed)
    logistics = _amount("extra_logistics_aed", extra_logistics_aed)
    demurrage = _amount("demurrage_aed", demurrage_aed)
    if clearance == "mainland":
        duty = cif * CUSTOMS_DUTY_RATE
        vat = (cif + duty) * VAT_RATE
    elif clearance == "free_zone":
        duty = vat = 0.0
    else:
        raise ValueError("clearance must be 'mainland' or 'free_zone'")
    return LandedCost(
        cif_value_aed=round(cif, 2),
        customs_duty_aed=round(duty, 2),
        import_vat_aed=round(vat, 2),
        extra_logistics_aed=round(logistics, 2),
        demurrage_aed=round(demurrage, 2),
        total_aed=round(cif + duty + vat + logistics + demurrage, 2),
    )
