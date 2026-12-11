"""Fetch and normalize public UAE logistics, port, and tariff series from World Bank Open Data API."""

from __future__ import annotations

import csv
import json
import subprocess
from pathlib import Path

OUT_DIR = Path(__file__).resolve().parents[1] / "data" / "public"

LPI_INDICATORS: list[tuple[str, str]] = [
    ("LP.LPI.OVRL.XQ", "LPI Overall Score (1-5)"),
    ("LP.LPI.CUST.XQ", "LPI Customs Clearance Efficiency (1-5)"),
    ("LP.LPI.INFR.XQ", "LPI Trade & Transport Infrastructure (1-5)"),
    ("LP.LPI.ITRN.XQ", "LPI International Shipments Ease (1-5)"),
    ("LP.LPI.LOGS.XQ", "LPI Logistics Services Quality (1-5)"),
    ("LP.LPI.TIME.XQ", "LPI Shipment Timeliness (1-5)"),
    ("LP.LPI.TRAC.XQ", "LPI Track & Trace Ability (1-5)"),
]

TRADE_INDICATORS: list[tuple[str, str]] = [
    ("IS.SHP.GOOD.TU", "Container Port Traffic (TEU)"),
    ("TM.TAX.MRCH.SM.AR.ZS", "Applied Tariff Simple Mean All Products (%)"),
    ("TM.TAX.MRCH.WM.AR.ZS", "Applied Tariff Weighted Mean All Products (%)"),
    ("TM.VAL.MRCH.CD.WT", "Merchandise Imports (Current USD)"),
    ("TX.VAL.MRCH.CD.WT", "Merchandise Exports (Current USD)"),
    ("NE.IMP.GNFS.ZS", "Imports of Goods & Services (% of GDP)"),
    ("NE.EXP.GNFS.ZS", "Exports of Goods & Services (% of GDP)"),
]


def fetch_wb_series(countries: str, indicator: str, label: str) -> list[dict[str, object]]:
    url = (
        f"https://api.worldbank.org/v2/country/{countries}/indicator/{indicator}"
        "?format=json&date=2010:2025&per_page=250"
    )
    proc = subprocess.run(
        ["curl", "-4", "-fsSL", "--max-time", "30", url],
        capture_output=True,
        text=True,
        check=True,
    )
    payload = json.loads(proc.stdout)
    if not isinstance(payload, list) or len(payload) < 2 or not payload[1]:
        return []
    rows: list[dict[str, object]] = []
    for item in payload[1]:
        val = item.get("value")
        if val is None:
            continue
        rows.append(
            {
                "country_iso3": item["countryiso3code"],
                "country_name": item["country"]["value"],
                "year": int(item["date"]),
                "indicator_code": indicator,
                "indicator_name": label,
                "value": round(float(val), 4),
            }
        )
    return rows


def write_csv(path: Path, rows: list[dict[str, object]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fieldnames = [
        "country_iso3",
        "country_name",
        "year",
        "indicator_code",
        "indicator_name",
        "value",
    ]
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)


def main() -> None:
    lpi_rows: list[dict[str, object]] = []
    for code, label in LPI_INDICATORS:
        lpi_rows.extend(fetch_wb_series("ARE;SAU;OMN;QAT;KWT;BHR;SGP", code, label))
    lpi_rows.sort(key=lambda r: (str(r["country_iso3"]), -int(r["year"]), str(r["indicator_code"])))
    write_csv(OUT_DIR / "uae_logistics_lpi_benchmarks.csv", lpi_rows)

    trade_rows: list[dict[str, object]] = []
    for code, label in TRADE_INDICATORS:
        trade_rows.extend(fetch_wb_series("ARE", code, label))
    trade_rows.sort(key=lambda r: (-int(r["year"]), str(r["indicator_code"])))
    write_csv(OUT_DIR / "uae_trade_port_tariffs.csv", trade_rows)

    print(f"Wrote {len(lpi_rows)} LPI rows and {len(trade_rows)} UAE trade/port rows into {OUT_DIR}")


if __name__ == "__main__":
    main()
