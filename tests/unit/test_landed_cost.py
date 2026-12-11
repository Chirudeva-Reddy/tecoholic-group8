import pytest

from supplychain_copilot.tools.landed_cost import calculate_landed_cost


def test_mainland_duty_and_vat():
    cost = calculate_landed_cost(
        100_000, "mainland", extra_logistics_aed=3_000, demurrage_aed=1_200
    )

    assert cost.customs_duty_aed == pytest.approx(5_000)
    assert cost.import_vat_aed == pytest.approx(5_250)
    assert cost.total_aed == pytest.approx(114_450)


def test_free_zone_defers_duty_and_vat():
    cost = calculate_landed_cost(100_000, "free_zone", extra_logistics_aed=3_000)

    assert cost.customs_duty_aed == 0
    assert cost.import_vat_aed == 0
    assert cost.total_aed == pytest.approx(103_000)


@pytest.mark.parametrize(
    ("args", "kwargs"),
    [
        ((-1, "mainland"), {}),
        ((float("inf"), "mainland"), {}),
        ((100, "mainland"), {"demurrage_aed": float("nan")}),
        ((100, "mainland"), {"extra_logistics_aed": "5"}),
        ((100, "offshore"), {}),
    ],
)
def test_invalid_inputs_raise(args, kwargs):
    with pytest.raises(ValueError):
        calculate_landed_cost(*args, **kwargs)
