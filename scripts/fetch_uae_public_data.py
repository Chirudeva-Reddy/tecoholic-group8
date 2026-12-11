"""Fetch public UAE logistics, port and tariff benchmarks from the World Bank API.

Writes two CSVs to data/public/ and validates them before replacing any file:

* uae_logistics_lpi_benchmarks.csv: Logistics Performance Index (LPI) scores
  for the UAE, the other GCC states and Singapore, one row per country and
  LPI survey year, with all seven LPI scores present.
* uae_trade_port_tariffs.csv: UAE container port traffic (TEU), applied
  tariff means and merchandise trade value, one row per indicator and year.

Source: World Bank Open Data API (https://api.worldbank.org/v2), licensed
CC BY 4.0. Uses only the standard library so it runs before installing the
project. Run from the repository root: python3 scripts/fetch_uae_public_data.py
"""

from __future__ import annotations

import csv
import io
import json
import math
import re
import sys
import time
import urllib.error
import urllib.request
from dataclasses import dataclass
from datetime import date
from pathlib import Path

API_ROOT = "https://api.worldbank.org/v2"
OUTPUT_DIRECTORY = Path(__file__).resolve().parents[1] / "data" / "public"
LPI_FILE = OUTPUT_DIRECTORY / "uae_logistics_lpi_benchmarks.csv"
TRADE_FILE = OUTPUT_DIRECTORY / "uae_trade_port_tariffs.csv"

LPI_COUNTRIES = ("ARE", "BHR", "KWT", "OMN", "QAT", "SAU", "SGP")
TRADE_COUNTRIES = ("ARE",)

# Column name -> World Bank indicator code. All scores are 1 (low) to 5 (high).
LPI_INDICATORS = {
    "lpi_overall": "LP.LPI.OVRL.XQ",
    "lpi_customs": "LP.LPI.CUST.XQ",
    "lpi_infrastructure": "LP.LPI.INFR.XQ",
    "lpi_international_shipments": "LP.LPI.ITRN.XQ",
    "lpi_logistics_competence": "LP.LPI.LOGS.XQ",
    "lpi_tracking_tracing": "LP.LPI.TRAC.XQ",
    "lpi_timeliness": "LP.LPI.TIME.XQ",
}

# Indicator code -> (unit, inclusive lower bound, inclusive upper bound).
TRADE_INDICATORS = {
    "IS.SHP.GOOD.TU": ("TEU", 1.0, math.inf),
    "TM.TAX.MRCH.SM.AR.ZS": ("percent", 0.0, 100.0),
    "TM.TAX.MRCH.WM.AR.ZS": ("percent", 0.0, 100.0),
    "TM.VAL.MRCH.CD.WT": ("current USD", 1.0, math.inf),
    "TX.VAL.MRCH.CD.WT": ("current USD", 1.0, math.inf),
}

LPI_HEADERS = ("country_iso3", "country_name", "year", *LPI_INDICATORS)
TRADE_HEADERS = (
    "country_iso3",
    "country_name",
    "year",
    "indicator_code",
    "indicator_name",
    "value",
    "unit",
)
ISO3 = re.compile(r"^[A-Z]{3}$")


@dataclass(frozen=True)
class Observation:
    country_iso3: str
    country_name: str
    year: int
    indicator_code: str
    indicator_name: str
    value: float


def _get_json(url: str, attempts: int = 4) -> object:
    for attempt in range(1, attempts + 1):
        try:
            with urllib.request.urlopen(url, timeout=60) as response:
                return json.load(response)
        except (urllib.error.URLError, TimeoutError, json.JSONDecodeError) as error:
            if attempt == attempts:
                raise RuntimeError(f"World Bank API request failed: {url}") from error
            time.sleep(2**attempt)
    raise AssertionError("unreachable")


def fetch_indicator(indicator: str, countries: tuple[str, ...]) -> list[Observation]:
    """Return every non-null observation of one indicator for the countries."""
    url = (
        f"{API_ROOT}/country/{';'.join(countries)}/indicator/{indicator}"
        "?format=json&source=2&per_page=2000"
    )
    payload = _get_json(url)
    if not isinstance(payload, list) or len(payload) != 2 or payload[1] is None:
        raise RuntimeError(f"Unexpected World Bank response for {indicator}: {payload!r:.200}")
    if payload[0].get("pages", 1) != 1:
        raise RuntimeError(f"{indicator} returned more than one page; raise per_page")

    observations = []
    for record in payload[1]:
        if record["value"] is None:
            continue
        observations.append(
            Observation(
                country_iso3=record["countryiso3code"],
                country_name=record["country"]["value"],
                year=int(record["date"]),
                indicator_code=record["indicator"]["id"],
                indicator_name=record["indicator"]["value"],
                value=float(record["value"]),
            )
        )
    return observations


def build_lpi_rows(observations: dict[str, list[Observation]]) -> list[dict[str, object]]:
    """Pivot LPI scores to one row per country and year with all scores present."""
    by_key: dict[tuple[str, int], dict[str, object]] = {}
    for column, indicator in LPI_INDICATORS.items():
        for observation in observations[indicator]:
            row = by_key.setdefault(
                (observation.country_iso3, observation.year),
                {
                    "country_iso3": observation.country_iso3,
                    "country_name": observation.country_name,
                    "year": observation.year,
                },
            )
            row[column] = round(observation.value, 4)

    complete = [row for row in by_key.values() if all(c in row for c in LPI_INDICATORS)]
    incomplete = len(by_key) - len(complete)
    if incomplete:
        print(f"  dropped {incomplete} LPI country-years missing a score", file=sys.stderr)
    return sorted(complete, key=lambda row: (row["year"], row["country_iso3"]))


def build_trade_rows(observations: dict[str, list[Observation]]) -> list[dict[str, object]]:
    rows = [
        {
            "country_iso3": observation.country_iso3,
            "country_name": observation.country_name,
            "year": observation.year,
            "indicator_code": observation.indicator_code,
            "indicator_name": observation.indicator_name,
            "value": round(observation.value, 4),
            "unit": TRADE_INDICATORS[observation.indicator_code][0],
        }
        for indicator in TRADE_INDICATORS
        for observation in observations[indicator]
    ]
    return sorted(rows, key=lambda row: (row["year"], row["indicator_code"], row["country_iso3"]))


def _check_common(row: dict[str, object], line: int, allowed: tuple[str, ...]) -> None:
    iso3 = row["country_iso3"]
    if not isinstance(iso3, str) or not ISO3.match(iso3) or iso3 not in allowed:
        raise ValueError(f"line {line}: invalid ISO-3 code {iso3!r}")
    if not str(row["country_name"]).strip():
        raise ValueError(f"line {line}: empty country_name")
    year = row["year"]
    if not isinstance(year, int) or not 1960 <= year <= date.today().year:
        raise ValueError(f"line {line}: invalid year {year!r}")


def _check_number(value: object, low: float, high: float, field: str, line: int) -> None:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError(f"line {line}: {field} is not numeric")
    if not math.isfinite(value) or not low <= value <= high:
        raise ValueError(f"line {line}: {field}={value} outside [{low}, {high}]")


def validate_lpi_rows(rows: list[dict[str, object]]) -> None:
    if not rows:
        raise ValueError("no LPI rows")
    keys = [(row["year"], row["country_iso3"]) for row in rows]
    if keys != sorted(keys) or len(keys) != len(set(keys)):
        raise ValueError("LPI rows must be unique and sorted by year, then country")
    for line, row in enumerate(rows, start=2):
        _check_common(row, line, LPI_COUNTRIES)
        for column in LPI_INDICATORS:
            _check_number(row.get(column), 1.0, 5.0, column, line)
    if "ARE" not in {row["country_iso3"] for row in rows}:
        raise ValueError("no UAE LPI rows")


def validate_trade_rows(rows: list[dict[str, object]]) -> None:
    if not rows:
        raise ValueError("no trade rows")
    keys = [(row["year"], row["indicator_code"], row["country_iso3"]) for row in rows]
    if keys != sorted(keys) or len(keys) != len(set(keys)):
        raise ValueError("trade rows must be unique and sorted by year, then indicator")
    for line, row in enumerate(rows, start=2):
        _check_common(row, line, TRADE_COUNTRIES)
        code = row["indicator_code"]
        if code not in TRADE_INDICATORS:
            raise ValueError(f"line {line}: unexpected indicator {code!r}")
        unit, low, high = TRADE_INDICATORS[code]
        if row["unit"] != unit or not str(row["indicator_name"]).strip():
            raise ValueError(f"line {line}: unit or indicator name mismatch")
        _check_number(row["value"], low, high, "value", line)
    missing = set(TRADE_INDICATORS) - {row["indicator_code"] for row in rows}
    if missing:
        raise ValueError(f"no observations for {sorted(missing)}")


def _to_csv(rows: list[dict[str, object]], headers: tuple[str, ...]) -> str:
    buffer = io.StringIO()
    writer = csv.DictWriter(buffer, fieldnames=headers, lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)
    return buffer.getvalue()


def main() -> int:
    print("Fetching World Bank indicators...")
    lpi_observations = {}
    for indicator in LPI_INDICATORS.values():
        print(f"  {indicator}")
        lpi_observations[indicator] = fetch_indicator(indicator, LPI_COUNTRIES)
    trade_observations = {}
    for indicator in TRADE_INDICATORS:
        print(f"  {indicator}")
        trade_observations[indicator] = fetch_indicator(indicator, TRADE_COUNTRIES)

    lpi_rows = build_lpi_rows(lpi_observations)
    trade_rows = build_trade_rows(trade_observations)
    validate_lpi_rows(lpi_rows)
    validate_trade_rows(trade_rows)

    OUTPUT_DIRECTORY.mkdir(parents=True, exist_ok=True)
    LPI_FILE.write_text(_to_csv(lpi_rows, LPI_HEADERS), encoding="utf-8")
    TRADE_FILE.write_text(_to_csv(trade_rows, TRADE_HEADERS), encoding="utf-8")
    print(f"Wrote {len(lpi_rows)} rows to {LPI_FILE.relative_to(OUTPUT_DIRECTORY.parents[1])}")
    print(f"Wrote {len(trade_rows)} rows to {TRADE_FILE.relative_to(OUTPUT_DIRECTORY.parents[1])}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
