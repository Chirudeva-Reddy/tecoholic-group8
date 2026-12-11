from dataclasses import replace
from datetime import date

import pytest

from supplychain_copilot.tools.contract_impact import (
    BillOfLading,
    CustomerContract,
    calculate_exposure,
    destination_charges_payer,
)


BL = BillOfLading(
    bl_number="SYNTH-BL-0001",
    incoterm="CIF",
    containers=2,
    free_time_days=4,
    demurrage_aed_per_container_day=350,
)
CONTRACT = CustomerContract(
    contract_value_aed=200_000,
    required_delivery=date(2026, 10, 14),
    grace_days=2,
    penalty_rate_per_day=0.01,
    penalty_cap_rate=0.05,
    force_majeure_events=("Hormuz closure", "war"),
)
ARRIVAL = date(2026, 10, 15)


def exposure(
    bl=BL,
    contract=CONTRACT,
    exit_offset=7,
    delivered=date(2026, 10, 23),
    cause="congestion",
):
    port_exit = date.fromordinal(ARRIVAL.toordinal() + exit_offset)
    return calculate_exposure(bl, contract, ARRIVAL, port_exit, delivered, cause)


def test_demurrage_beyond_free_time():
    result = exposure(exit_offset=7)

    assert result.port_days == 7
    assert result.demurrage_days == 3
    assert result.demurrage_aed == pytest.approx(3 * 2 * 350)
    assert exposure(exit_offset=4, delivered=date(2026, 10, 20)).demurrage_aed == 0


def test_destination_charges_payer_by_incoterm():
    assert destination_charges_payer("DDP") == "seller"
    assert destination_charges_payer("dpu") == "seller"
    assert destination_charges_payer("DAP") == "review"
    assert destination_charges_payer("FOB") == "buyer"
    assert exposure(
        bl=replace(BL, incoterm="DDP")
    ).importer_exposure_aed == pytest.approx(
        exposure(bl=replace(BL, incoterm="DDP")).penalty_aed
    )
    with pytest.raises(ValueError, match="Incoterm"):
        destination_charges_payer("FOB Jebel Ali")


def test_penalty_grace_cap_and_force_majeure_flag():
    # Delivered 9 days late, 2 grace days: 7 x 1% = 7%, capped at 5%.
    capped = exposure(delivered=date(2026, 10, 23))
    assert capped.late_days == 7
    assert capped.penalty_aed == pytest.approx(10_000)
    assert capped.importer_exposure_aed == pytest.approx(10_000 + 2_100)
    assert capped.force_majeure_review is False

    within_grace = exposure(exit_offset=1, delivered=date(2026, 10, 16))
    assert within_grace.late_days == 0
    assert within_grace.penalty_aed == 0

    one_day_late = exposure(exit_offset=1, delivered=date(2026, 10, 17))
    assert one_day_late.penalty_aed == pytest.approx(2_000)

    flagged = exposure(cause=" hormuz CLOSURE ")
    assert flagged.force_majeure_review is True
    assert flagged.penalty_aed == pytest.approx(10_000)


def test_early_delivery_has_no_penalty():
    result = calculate_exposure(
        BL,
        CONTRACT,
        date(2026, 10, 1),
        date(2026, 10, 2),
        date(2026, 10, 3),
        "congestion",
    )

    assert result.late_days == 0
    assert result.importer_exposure_aed == 0


@pytest.mark.parametrize(
    ("bl", "contract"),
    [
        (replace(BL, containers=0), CONTRACT),
        (replace(BL, free_time_days=-1), CONTRACT),
        (replace(BL, demurrage_aed_per_container_day=float("nan")), CONTRACT),
        (replace(BL, incoterm="XYZ"), CONTRACT),
        (BL, replace(CONTRACT, contract_value_aed=-5)),
        (BL, replace(CONTRACT, grace_days=1.5)),
        (BL, replace(CONTRACT, penalty_rate_per_day=2)),
        (BL, replace(CONTRACT, penalty_cap_rate=float("inf"))),
    ],
)
def test_invalid_inputs_raise(bl, contract):
    with pytest.raises(ValueError):
        exposure(bl=bl, contract=contract)


def test_out_of_order_dates_raise():
    with pytest.raises(ValueError, match="port_arrival"):
        calculate_exposure(
            BL, CONTRACT, ARRIVAL, date(2026, 10, 14), date(2026, 10, 20), "war"
        )
