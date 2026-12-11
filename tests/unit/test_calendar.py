from datetime import date

import pytest

from supplychain_copilot.tools.working_calendar import (
    add_working_days,
    leg_dates,
    load_calendars,
)


CALENDARS = load_calendars()
UAE = CALENDARS["UAE"]
KSA = CALENDARS["KSA"]


def test_weekend_mismatch_between_uae_and_ksa():
    wednesday = date(2026, 10, 7)

    assert add_working_days(wednesday, 2, UAE) == date(2026, 10, 9)  # Thu, Fri
    assert add_working_days(wednesday, 2, KSA) == date(2026, 10, 11)  # Thu, Sun


def test_holiday_skipped_and_ramadan_counts_three_quarters():
    # National Day holidays on Wed 2 and Thu 3 December 2026.
    assert add_working_days(date(2026, 12, 1), 1, UAE) == date(2026, 12, 4)

    ramadan_monday = date(2026, 3, 2)
    assert UAE.capacity(date(2026, 3, 3)) == pytest.approx(0.75)
    assert add_working_days(ramadan_monday, 1, UAE) == date(2026, 3, 4)
    assert add_working_days(ramadan_monday, 1.5, UAE) == date(2026, 3, 4)


def test_date_outside_coverage_raises():
    with pytest.raises(ValueError, match="does not cover"):
        add_working_days(date(2027, 12, 30), 5, UAE)


def test_zero_working_days_returns_start_even_on_weekend():
    saturday = date(2026, 10, 10)

    assert add_working_days(saturday, 0, UAE) == saturday


def test_leg_dates_mix_calendar_and_working_days():
    wednesday = date(2026, 10, 7)

    ends = leg_dates(wednesday, [(2, None), (1, "UAE"), (1, None)], CALENDARS)

    # Dwell to Fri 9, clearance on Mon 12 (UAE weekend), truck to Tue 13.
    assert ends == (date(2026, 10, 9), date(2026, 10, 12), date(2026, 10, 13))


@pytest.mark.parametrize("days", [-1, float("nan"), float("inf"), True])
def test_invalid_inputs_raise(days):
    with pytest.raises(ValueError):
        add_working_days(date(2026, 10, 7), days, UAE)


@pytest.mark.parametrize("legs", [[(1, "OMN")], [(1.5, None)], [(-1, None)]])
def test_invalid_legs_raise(legs):
    with pytest.raises(ValueError):
        leg_dates(date(2026, 10, 7), legs, CALENDARS)


@pytest.mark.parametrize(
    "content",
    [
        "not json",
        '{"coverage": {"start": "2026-13-01", "end": "2026-12-31"}, "ramadan_capacity": 0.75, "calendars": {}}',
        '{"coverage": {"start": "2026-01-01"}}',
        '{"coverage": {"start": "2026-01-01", "end": "2026-12-31"}, "ramadan_capacity": 2, "calendars": {}}',
        '{"coverage": {"start": "2026-01-01", "end": "2026-12-31"}, "ramadan_capacity": 0.75,'
        ' "calendars": {"UAE": {"weekend": ["Caturday"], "ramadan": [], "holidays": []}}}',
    ],
)
def test_malformed_calendar_file_raises(tmp_path, content):
    path = tmp_path / "calendar.json"
    path.write_text(content, encoding="utf-8")

    with pytest.raises(ValueError, match="calendar"):
        load_calendars(path)
