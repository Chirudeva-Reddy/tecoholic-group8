from dataclasses import replace
from datetime import date

import pytest

from supplychain_copilot.tools.corridors import (
    CorridorScenario,
    compare_corridors,
    load_corridors,
)
from supplychain_copilot.tools.working_calendar import load_calendars
from supplychain_copilot.tools.uae_benchmarks import load_port_alternatives


CALENDARS = load_calendars()
CORRIDORS = load_corridors()
SCENARIO = CorridorScenario(
    decision_date=date(2026, 10, 7),  # Wednesday
    original_eta=date(2026, 10, 10),
    reported_delay_days=5,
    containers=2,
    current_stock=30,
    daily_demand=10,
)


def test_corridors_ranked_by_shortage_then_cost():
    results = compare_corridors(SCENARIO, CORRIDORS, CALENDARS)

    assert [r.corridor_id for r in results] == [
        "khor_fakkan",
        "dwc_sea_air",
        "fujairah",
        "khalifa",
        "jebel_ali_wait",
    ]
    by_id = {r.corridor_id: r for r in results}
    # Jebel Ali: berth Thu 15, dwell to Sat 17, clears Mon 19 (UAE weekend), delivered Tue 20.
    jebel_ali = by_id["jebel_ali_wait"]
    assert (jebel_ali.port_arrival, jebel_ali.port_exit, jebel_ali.delivered) == (
        date(2026, 10, 15),
        date(2026, 10, 19),
        date(2026, 10, 20),
    )
    assert jebel_ali.shortage_days == pytest.approx(10)
    assert jebel_ali.extra_cost_aed == 0
    assert by_id["khor_fakkan"].delivered == date(2026, 10, 13)
    assert by_id["khor_fakkan"].shortage_days == pytest.approx(3)
    assert by_id["khor_fakkan"].extra_cost_aed == pytest.approx(5600)
    assert by_id["dwc_sea_air"].extra_cost_aed is None
    assert by_id["dwc_sea_air"].missing_inputs == ("cargo_weight_kg",)
    assert all(
        r.available and r.delivered and r.shortage_units is not None for r in results
    )


def test_sea_air_cost_uses_supplied_total_cargo_weight():
    results = compare_corridors(
        replace(SCENARIO, cargo_weight_kg=10000), CORRIDORS, CALENDARS
    )
    sea_air = next(result for result in results if result.corridor_id == "dwc_sea_air")
    assert sea_air.extra_cost_aed == 90000
    assert sea_air.missing_inputs == ()


def test_calendar_comparator_uses_same_port_rates():
    ports = {port.option_id: port for port in load_port_alternatives()}
    corridors = {corridor.id: corridor for corridor in CORRIDORS}
    assert corridors["khor_fakkan"].extra_cost_aed_per_container == (
        2 * ports["KFK"].extra_cost_aed_per_teu
    )
    assert (
        corridors["dwc_sea_air"].air_cost_aed_per_kg == ports["DWC"].air_cost_aed_per_kg
    )


def test_hormuz_closure_marks_gulf_ports_unavailable():
    results = compare_corridors(
        replace(SCENARIO, hormuz_closed=True), CORRIDORS, CALENDARS
    )

    unavailable = {r.corridor_id for r in results if not r.available}
    assert unavailable == {"jebel_ali_wait", "khalifa"}
    assert [r.available for r in results] == [True, True, True, False, False]
    assert all(
        r.delivered is None and r.unavailable_reason for r in results if not r.available
    )


def test_arrival_never_before_decision_date():
    late_decision = replace(
        SCENARIO, decision_date=date(2026, 10, 12), current_stock=1000
    )

    results = compare_corridors(late_decision, CORRIDORS, CALENDARS)

    assert all(r.port_arrival >= late_decision.decision_date for r in results)
    assert all(r.shortage_days == 0 for r in results)


@pytest.mark.parametrize(
    "change",
    [
        {"containers": 0},
        {"reported_delay_days": -1},
        {"reported_delay_days": 1.5},
        {"current_stock": float("nan")},
        {"daily_demand": 0},
        {"daily_demand": -3},
    ],
)
def test_invalid_inputs_raise(change):
    with pytest.raises(ValueError):
        compare_corridors(replace(SCENARIO, **change), CORRIDORS, CALENDARS)


@pytest.mark.parametrize(
    "content",
    [
        "{}",
        '{"corridors": [{"id": "x"}]}',
        '{"corridors": [{"id": "x", "name": "X", "mode": "sea", "inside_hormuz": "false", "base": "original_eta",'
        ' "offset_days": 0, "dwell_days": 1, "clearance_working_days": 1, "inland_days": 1,'
        ' "extra_cost_aed_per_container": 1}]}',
        '{"corridors": [{"id": "x", "name": "X", "mode": "sea", "inside_hormuz": false, "base": "moon",'
        ' "offset_days": 0, "dwell_days": 1, "clearance_working_days": 1, "inland_days": 1,'
        ' "extra_cost_aed_per_container": 1}]}',
        '{"corridors": [{"id": "x", "name": "X", "mode": "sea", "inside_hormuz": false, "base": "original_eta",'
        ' "offset_days": 0, "dwell_days": -1, "clearance_working_days": 1, "inland_days": 1,'
        ' "extra_cost_aed_per_container": 1}]}',
    ],
)
def test_malformed_corridor_file_raises(tmp_path, content):
    path = tmp_path / "corridors.json"
    path.write_text(content, encoding="utf-8")

    with pytest.raises(ValueError):
        load_corridors(path)
