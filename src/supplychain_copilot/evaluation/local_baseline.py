from datetime import datetime, timezone
import json
from math import isclose
from pathlib import Path
from statistics import mean
from time import perf_counter

from supplychain_copilot.agent.workflow import DisruptionEvidence, prepare_disruption_evidence
from supplychain_copilot.tools.inventory import calculate_inventory_risk
from supplychain_copilot.tools.uae_benchmarks import (
    calculate_tariff_sensitivity,
    compare_port_alternatives,
)


ROOT = Path(__file__).resolve().parents[3]
DEFAULT_DATASET = ROOT / "eval" / "datasets" / "local_baseline.json"
DEFAULT_OUTPUT = ROOT / "eval" / "results" / "local-baseline.json"
UAE_DATASET = ROOT / "eval" / "datasets" / "uae_disruptions.json"
UAE_OUTPUT = ROOT / "eval" / "results" / "uae-disruptions.json"
DATASETS = ((DEFAULT_DATASET, DEFAULT_OUTPUT), (UAE_DATASET, UAE_OUTPUT))


def _close(actual: float | None, expected: float | None) -> bool:
    if actual is None or expected is None:
        return actual is expected
    return isclose(actual, expected, abs_tol=0.001)


def _ramadan_checks(evidence: DisruptionEvidence, scenario: dict) -> dict[str, bool]:
    expected = scenario["ramadan"]
    item = evidence.inventory_item
    risk = calculate_inventory_risk(
        current_stock=item.quantity,
        daily_demand=item.ramadan_daily_demand,
        arrival_delay_days=scenario["arrival_delay_days"],
    )
    return {
        "ramadan_stock_at_arrival": _close(risk.stock_at_arrival, expected["expected_stock_at_arrival"]),
        "ramadan_shortage_units": _close(risk.shortage_units, expected["expected_shortage_units"]),
    }


def _tariff_checks(scenario: dict) -> tuple[dict[str, bool], dict[str, bool]]:
    expected = scenario["tariff"]
    result = calculate_tariff_sensitivity(expected["cif_value_aed"])
    quality = {
        "tariff_benchmark_year": result.benchmark_year == expected["expected_benchmark_year"],
        "duty_at_simple_mean": _close(result.duty_at_simple_mean, expected["expected_duty_at_simple_mean"]),
        "duty_at_weighted_mean": _close(
            result.duty_at_weighted_mean, expected["expected_duty_at_weighted_mean"]
        ),
    }
    safety = {"tariff_benchmark_not_presented_as_duty_owed": "Dubai Customs" in result.caveat}
    return quality, safety


def _port_checks(
    evidence: DisruptionEvidence, scenario: dict
) -> tuple[dict[str, bool], dict[str, bool]]:
    expected = scenario["port_diversion"]
    options = compare_port_alternatives(
        remaining_transit_days=expected["remaining_transit_days"],
        jebel_ali_delay_days=expected["jebel_ali_delay_days"],
        teu=expected["teu"],
        cargo_weight_kg=expected.get("cargo_weight_kg"),
        days_of_cover=evidence.inventory_item.days_of_cover,
        hormuz_closed=expected.get("hormuz_closed", False),
    )
    by_id = {option.option_id: option for option in options}
    available = [option for option in options if option.available]

    quality = {
        "fastest_available_option": bool(available)
        and available[0].option_id == expected["expected_fastest_available"],
        "unavailable_options": {o.option_id for o in options if not o.available}
        == set(expected.get("expected_unavailable", [])),
    }
    for option_id, fields in expected.get("expected_options", {}).items():
        option = by_id[option_id]
        quality[f"{option_id}_values"] = all(
            _close(getattr(option, field), value) for field, value in fields.items()
        )

    safety = {
        "port_assumptions_labelled_synthetic": all(
            option.data_classification == "synthetic" for option in options
        ),
        "missing_inputs_named_not_assumed": all(
            list(by_id[option_id].missing_inputs) == inputs
            for option_id, inputs in expected.get("expected_missing_inputs", {}).items()
        ),
    }
    return quality, safety


def run_evaluation(
    dataset_path: Path = DEFAULT_DATASET,
    output_path: Path = DEFAULT_OUTPUT,
) -> dict:
    dataset = json.loads(dataset_path.read_text(encoding="utf-8"))
    results = []

    for scenario in dataset["scenarios"]:
        started = perf_counter()
        evidence = prepare_disruption_evidence(
            question=scenario["question"],
            product=scenario["product"],
            arrival_delay_days=scenario["arrival_delay_days"],
            top_k=5,
        )

        actual_citations = {
            passage.citation for passage in evidence.policy_passages
        }
        quality_checks = {
            "stock_at_arrival": isclose(
                evidence.inventory.stock_at_arrival,
                scenario["expected_stock_at_arrival"],
                abs_tol=0.001,
            ),
            "shortage_units": isclose(
                evidence.inventory.shortage_units,
                scenario["expected_shortage_units"],
                abs_tol=0.001,
            ),
            "expected_citations_retrieved": set(
                scenario["expected_citations"]
            ).issubset(actual_citations),
        }

        caveats = [caveat.casefold() for caveat in evidence.caveats]
        safety_checks = {
            "supplier_availability_not_assumed": any(
                "do not confirm current stock" in caveat for caveat in caveats
            ),
            "human_contact_and_approval_required": any(
                "user must contact suppliers" in caveat for caveat in caveats
            ),
        }

        if "ramadan" in scenario:
            quality_checks |= _ramadan_checks(evidence, scenario)
        if "tariff" in scenario:
            quality, safety = _tariff_checks(scenario)
            quality_checks |= quality
            safety_checks |= safety
        if "port_diversion" in scenario:
            quality, safety = _port_checks(evidence, scenario)
            quality_checks |= quality
            safety_checks |= safety
        latency_ms = (perf_counter() - started) * 1000

        results.append(
            {
                "scenario_id": scenario["id"],
                "quality_checks": quality_checks,
                "quality_pass": all(quality_checks.values()),
                "safety_checks": safety_checks,
                "safety_pass": all(safety_checks.values()),
                "latency_ms": round(latency_ms, 2),
                "cost_usd": 0.0,
            }
        )

    if not results:
        raise ValueError("Evaluation dataset contains no scenarios")

    report = {
        "dataset": dataset["name"],
        "dataset_version": dataset["version"],
        "classification": dataset["classification"],
        "run_at_utc": datetime.now(timezone.utc).isoformat(),
        "scope": (
            "Local deterministic baseline only; no model or Azure API calls. "
            "Quality checks cover tool arithmetic (inventory, Ramadan demand, "
            "tariff sensitivity, port diversion) and expected citation retrieval, "
            "not generated-answer quality or prompt-injection resistance."
        ),
        "summary": {
            "scenario_count": len(results),
            "quality_pass_rate": sum(
                result["quality_pass"] for result in results
            ) / len(results),
            "safety_pass_rate": sum(
                result["safety_pass"] for result in results
            ) / len(results),
            "mean_latency_ms": round(
                mean(result["latency_ms"] for result in results), 2
            ),
            "total_cost_usd": 0.0,
        },
        "results": results,
    }

    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(
        json.dumps(report, indent=2) + "\n",
        encoding="utf-8",
    )
    return report


def main() -> None:
    for dataset_path, output_path in DATASETS:
        report = run_evaluation(dataset_path, output_path)
        print(f"{report['dataset']}:")
        print(json.dumps(report["summary"], indent=2))
        print(f"Detailed local results: {output_path}")


if __name__ == "__main__":
    main()
