from dataclasses import dataclass
from math import isfinite


@dataclass(frozen=True)
class InventoryRisk:
    days_until_stockout: float
    stock_at_arrival: float
    shortage_units: float


def _validate_non_negative(name: str, value: float) -> None:
    if isinstance(value, bool) or not isfinite(value) or value < 0:
        raise ValueError(f"{name} must be a finite, non-negative number")


def calculate_inventory_risk(
    current_stock: float,
    daily_demand: float,
    arrival_delay_days: float,
    safety_stock: float = 0,
) -> InventoryRisk:
    """Estimate stockout timing and shortage before a delayed shipment arrives."""
    _validate_non_negative("current_stock", current_stock)
    _validate_non_negative("daily_demand", daily_demand)
    _validate_non_negative("arrival_delay_days", arrival_delay_days)
    _validate_non_negative("safety_stock", safety_stock)

    if daily_demand == 0:
        raise ValueError("daily_demand must be greater than zero")

    days_until_stockout = current_stock / daily_demand
    demand_before_arrival = daily_demand * arrival_delay_days
    stock_at_arrival = max(0.0, current_stock - demand_before_arrival)
    shortage_units = max(
        0.0,
        demand_before_arrival + safety_stock - current_stock,
    )

    return InventoryRisk(
        days_until_stockout=days_until_stockout,
        stock_at_arrival=stock_at_arrival,
        shortage_units=shortage_units,
    )