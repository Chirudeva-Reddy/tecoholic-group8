# Public UAE benchmark data

**Classification: public.** These files come from the World Bank Open Data API
(<https://api.worldbank.org/v2>, source 2: World Development Indicators), licensed
[CC BY 4.0](https://datacatalog.worldbank.org/public-licenses#cc-by). They contain
country-level statistics only: no personal or company data.

Regenerate both files from the repository root (standard library only, about three minutes):

```bash
python3 scripts/fetch_uae_public_data.py
```

The script validates every row before it writes anything. Last fetched on 2026-12-11.
Typed loaders and the tools that use these files are in
`src/supplychain_copilot/tools/uae_benchmarks.py`.

## `uae_logistics_lpi_benchmarks.csv`

World Bank Logistics Performance Index scores (1 = low, 5 = high) for the UAE (ARE),
the other GCC states (BHR, KWT, OMN, QAT, SAU) and Singapore (SGP), one row per
country and LPI survey year. Each row has all seven scores. Sorted by year, then
country.

| Column | World Bank indicator |
|---|---|
| `lpi_overall` | `LP.LPI.OVRL.XQ` |
| `lpi_customs` | `LP.LPI.CUST.XQ`, efficiency of customs clearance |
| `lpi_infrastructure` | `LP.LPI.INFR.XQ` |
| `lpi_international_shipments` | `LP.LPI.ITRN.XQ` |
| `lpi_logistics_competence` | `LP.LPI.LOGS.XQ` |
| `lpi_tracking_tracing` | `LP.LPI.TRAC.XQ` |
| `lpi_timeliness` | `LP.LPI.TIME.XQ`, shipments reaching the consignee on time |

The World Bank labels the latest survey (published as LPI 2023) as year 2022.
Its scores are rounded to one decimal place.

## `uae_trade_port_tariffs.csv`

UAE indicators in long format (`country_iso3, country_name, year, indicator_code,
indicator_name, value, unit`), sorted by year, then indicator code.

| Indicator | Unit | Meaning |
|---|---|---|
| `IS.SHP.GOOD.TU` | TEU | Container port traffic, **all UAE ports combined** (not Jebel Ali alone) |
| `TM.TAX.MRCH.SM.AR.ZS` | percent | Applied tariff rate, simple mean, all products |
| `TM.TAX.MRCH.WM.AR.ZS` | percent | Applied tariff rate, trade-weighted mean, all products |
| `TM.VAL.MRCH.CD.WT` | current USD | Merchandise imports |
| `TX.VAL.MRCH.CD.WT` | current USD | Merchandise exports |

Coverage differs by indicator. Tariff means end in 2021, container traffic in 2024.

## Limits

- Tariff means are national averages across all products. They are a benchmark for
  sensitivity analysis, **not** the duty owed on a shipment, which depends on its HS
  code, origin and clearance route. Duty owed must be confirmed with Dubai Customs.
- LPI scores are perception surveys of logistics professionals, published every few
  years. They compare countries; they do not predict a single shipment's clearance time.
