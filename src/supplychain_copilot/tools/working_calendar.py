"""UAE and KSA working-day arithmetic for deterministic ETAs."""

from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from datetime import date, timedelta
import json
from math import isfinite
from pathlib import Path


REPOSITORY_ROOT = Path(__file__).resolve().parents[3]
DEFAULT_CALENDAR_FILE = REPOSITORY_ROOT / "data" / "synthetic" / "gcc_calendar.json"
WEEKDAYS = (
    "Monday",
    "Tuesday",
    "Wednesday",
    "Thursday",
    "Friday",
    "Saturday",
    "Sunday",
)
_EPSILON = 1e-9


@dataclass(frozen=True)
class WorkCalendar:
    code: str
    weekend: frozenset[int]
    holidays: frozenset[date]
    ramadan: tuple[tuple[date, date], ...]
    ramadan_capacity: float
    coverage_start: date
    coverage_end: date

    def capacity(self, day: date) -> float:
        """Fraction of a normal working day available on this date."""
        if not self.coverage_start <= day <= self.coverage_end:
            raise ValueError(f"{self.code} calendar does not cover {day.isoformat()}")
        if day.weekday() in self.weekend or day in self.holidays:
            return 0.0
        if any(start <= day <= end for start, end in self.ramadan):
            return self.ramadan_capacity
        return 1.0


def _date(value: object, field: str, source: Path) -> date:
    try:
        return date.fromisoformat(str(value))
    except ValueError as error:
        raise ValueError(f"{source}: {field} has invalid date {value!r}") from error


def load_calendars(path: str | Path = DEFAULT_CALENDAR_FILE) -> dict[str, WorkCalendar]:
    source = Path(path)
    try:
        raw = json.loads(source.read_text(encoding="utf-8"))
        coverage = raw["coverage"]
        start = _date(coverage["start"], "coverage.start", source)
        end = _date(coverage["end"], "coverage.end", source)
        capacity = float(raw["ramadan_capacity"])
        entries = raw["calendars"].items()
    except (
        OSError,
        KeyError,
        TypeError,
        AttributeError,
        json.JSONDecodeError,
    ) as error:
        raise ValueError(f"{source}: calendar file is missing or malformed") from error
    if not 0 < capacity <= 1:
        raise ValueError(f"{source}: ramadan_capacity must be in (0, 1]")

    calendars = {}
    for code, entry in entries:
        try:
            weekend = frozenset(WEEKDAYS.index(name) for name in entry["weekend"])
            ramadan = tuple(
                (
                    _date(first, f"{code}.ramadan", source),
                    _date(last, f"{code}.ramadan", source),
                )
                for first, last in entry["ramadan"]
            )
            holidays = frozenset(
                _date(day, f"{code}.holidays", source) for day in entry["holidays"]
            )
        except (KeyError, TypeError, ValueError) as error:
            raise ValueError(f"{source}: calendar {code} is malformed") from error
        calendars[code] = WorkCalendar(
            code, weekend, holidays, ramadan, capacity, start, end
        )
    return calendars


def add_working_days(start: date, working_days: float, calendar: WorkCalendar) -> date:
    """Return the date on which work starting the day after `start` completes."""
    if isinstance(working_days, bool) or not isfinite(working_days) or working_days < 0:
        raise ValueError("working_days must be a finite, non-negative number")
    remaining = float(working_days)
    day = start
    while remaining > _EPSILON:
        day += timedelta(days=1)
        remaining -= calendar.capacity(day)
    return day


def leg_dates(
    start: date,
    legs: Sequence[tuple[float, str | None]],
    calendars: Mapping[str, WorkCalendar],
) -> tuple[date, ...]:
    """End date of each leg; a leg's calendar code None means plain calendar days."""
    ends = []
    day = start
    for days, code in legs:
        if code is None:
            if isinstance(days, bool) or not isinstance(days, int) or days < 0:
                raise ValueError(
                    "calendar-day legs need a non-negative whole number of days"
                )
            day += timedelta(days=days)
        else:
            if code not in calendars:
                raise ValueError(f"unknown calendar {code!r}")
            day = add_working_days(day, days, calendars[code])
        ends.append(day)
    return tuple(ends)
