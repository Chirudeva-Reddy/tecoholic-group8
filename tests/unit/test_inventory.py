import pytest

from supplychain_copilot.tools.inventory import calculate_inventory_risk


def test_five_day_delay_with_three_days_of_stock():
    risk = calculate_inventory_risk(
        current_stock=30,
        daily_demand=10,
        arrival_delay_days=5,
    )

    assert risk.days_until_stockout == pytest.approx(3)
    assert risk.stock_at_arrival == 0
    assert risk.shortage_units == pytest.approx(20)


def test_safety_stock_is_included_in_shortage():
    risk = calculate_inventory_risk(
        current_stock=30,
        daily_demand=10,
        arrival_delay_days=2,
        safety_stock=10,
    )

    assert risk.shortage_units == pytest.approx(0)


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("current_stock", -1),
        ("daily_demand", -1),
        ("arrival_delay_days", -1),
        ("safety_stock", -1),
        ("daily_demand", 0),
    ],
)
def test_invalid_inputs_are_rejected(field, value):
    values = {
        "current_stock": 30,
        "daily_demand": 10,
        "arrival_delay_days": 5,
        "safety_stock": 0,
    }
    values[field] = value

    with pytest.raises(ValueError):
        calculate_inventory_risk(**values)