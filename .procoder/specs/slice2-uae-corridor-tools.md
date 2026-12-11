# slice2-uae-corridor-tools

Status: complete

## Problem

When a Dubai-bound shipment is disrupted (Red Sea diversion, Hormuz closure,
Jebel Ali congestion), a planner today estimates new ETAs, rerouting costs,
demurrage and customer-contract penalties by hand in spreadsheets, ignoring
the UAE/KSA weekend mismatch and Ramadan working hours. Masar's design rule
is that every number comes from a deterministic, typed, tested tool, and
the copilot currently has only an inventory-depletion tool. Slice 3's agent
pipeline needs these tools before it can recommend anything.

## Users

- Logistics planner at a Dubai importer: needs ranked corridor options with
  arrival date, extra cost and shortage days, and the money at stake.
- Masar agent pipeline (Slice 3): calls the tools and explains the results;
  it never computes a number itself.
- Reviewers/assessors: need every rate and date traceable to a labelled
  data file.

## In scope

- [S-1] Working-day calendar for UAE (Sat-Sun weekend) and KSA (Fri-Sat
  weekend) with public holidays and Ramadan reduced capacity, loaded from
  a labelled data file, and an ETA function that adds calendar days or
  working days per leg.
- [S-2] Corridor comparator for the alternatives to Jebel Ali (Khalifa,
  Khor Fakkan, Fujairah, sea-air via DWC): arrival date, extra cost,
  stockout/shortage impact, and availability when Hormuz is closed.
- [S-3] Landed-cost calculator: CIF value, customs duty and VAT for
  mainland clearance vs free-zone (JAFZA) storage, plus extra logistics
  costs.
- [S-4] B/L and customer-contract exposure: demurrage beyond free time,
  who bears destination charges under the B/L Incoterm (DAP flagged for
  human review), late-delivery
  penalty with grace days and cap, and a force-majeure flag for human
  review.

## Out of scope

- Model calls, prompts, RAG, API endpoints (Slices 3-4).
- Parsing B/L or contract PDFs; the tools take typed fields.
- HS-code specific duty rates, exemptions, anti-dumping duties.
- Live freight quotes, live vessel tracking, FX conversion (all AED).
- Deciding whether force majeure applies (a legal judgement for a human).

## Constraints

- Pure Python stdlib + existing deps; no new dependency.
- Deterministic: same inputs give same outputs; no clock reads inside tools.
- All money in AED, rounded to 2 decimals only at output.
- Data files are synthetic or public and labelled as such.
- Inputs validated at the boundary (finite, non-negative, known codes).

- Decisions: Ramadan capacity 0.75 (6 of 8 hours); importer
  perspective (B/L inbound, contract outbound to customer); corridor
  figures are synthetic planning estimates.

## Interfaces

- `tools/working_calendar.py` (not `calendar.py`, to avoid shadowing the
  stdlib): `load_calendars(path) -> dict[str, WorkCalendar]`,
  `add_working_days(start, days, calendar) -> date`,
  `leg_dates(start, legs, calendars) -> tuple[date, ...]`.
- `tools/corridors.py`: `load_corridors(path)`,
  `compare_corridors(scenario, corridors, calendars) -> list[CorridorResult]`.
- `tools/landed_cost.py`: `calculate_landed_cost(...) -> LandedCost`.
- `tools/contract_impact.py`: `calculate_exposure(bl, contract,
port_arrival, port_exit, delivered, disruption_cause) -> Exposure`.

## Data

- `data/synthetic/gcc_calendar.json`: weekends, holidays and Ramadan
  ranges for UAE and KSA, 2026-2027. Islamic dates are approximate
  (moon-sighting dependent) and labelled so.
- `data/synthetic/uae_port_alternatives.csv`: port transit, dwell,
  inland, cost per TEU or kilogram, and Hormuz assumptions shared by both
  comparators. The calendar comparator adds one UAE clearance working day.
- General customs duty (5%) and VAT (5%) rates are constants in
  `tools/landed_cost.py` with their legal source named beside them.

## Edge cases

- Start date on a weekend or holiday; zero working days.
- Ramadan capacity making a 1-day clearance span 2 days.
- Hormuz closed: corridors inside the Gulf are unavailable, not dropped.
- Zero daily demand; stock that outlasts every option.
- Port dwell exactly equal to free time (no demurrage).
- Late days within grace; penalty above cap.
- Delivery before required date.
- Unknown Incoterm or calendar code.

## Failure modes

- Missing or malformed data file: raise `ValueError` naming the file and
  field; never default silently.
- Calendar data does not cover the date range: raise `ValueError` instead
  of treating unknown dates as working days.

## Acceptance criteria

- [ ] [S-1] `tests/unit/test_calendar.py::test_weekend_mismatch_between_uae_and_ksa`, run by `procoder test`: 2 working days from a Wednesday end Friday
      in UAE and Sunday in KSA; fails if the weekends are swapped or ignored.
- [ ] [S-1] `tests/unit/test_calendar.py::test_holiday_skipped_and_ramadan_counts_three_quarters`, run by `procoder test`; fails if holidays count as working days or
      Ramadan capacity is ignored.
- [ ] [S-1] `tests/unit/test_calendar.py::test_date_outside_coverage_raises`, run by `procoder test`; fails if uncovered dates are treated as
      working days.
- [ ] [S-2] `tests/unit/test_corridors.py::test_corridors_ranked_by_shortage_then_cost`, run by `procoder test`; fails if arrival, shortage or the order differs, or missing sea-air weight is not reported.
- [ ] [S-2] `tests/unit/test_corridors.py::test_hormuz_closure_marks_gulf_ports_unavailable`, run by `procoder test`; fails if Jebel Ali or Khalifa stay
      available or the east-coast options disappear.
- [ ] [S-3] `tests/unit/test_landed_cost.py::test_mainland_duty_and_vat` and `::test_free_zone_defers_duty_and_vat`, run by `procoder test`; fail if duty is not 5% of CIF, VAT
      not 5% of CIF plus duty, or JAFZA storage is charged.
- [ ] [S-4] `tests/unit/test_contract_impact.py::test_demurrage_beyond_free_time`, run by `procoder test`; fails if demurrage is charged at
      exactly free time or not multiplied by containers.
- [ ] [S-4] `tests/unit/test_contract_impact.py::test_destination_charges_payer_by_incoterm`, run by `procoder test`; fails if DDP/DPU are billed to the
      buyer, DAP is not flagged for review, or an unknown Incoterm is accepted.
- [ ] [S-4] `tests/unit/test_contract_impact.py::test_penalty_grace_cap_and_force_majeure_flag`, run by `procoder test`; fails if grace or cap is ignored or
      force majeure zeroes the penalty.
- [ ] [S-1] [S-2] [S-3] [S-4] `test_invalid_inputs_raise` in each of the four test files, run by
      `procoder test`; fails if a negative, non-finite or unknown input is
      accepted.

## Open questions

<!-- none -->
