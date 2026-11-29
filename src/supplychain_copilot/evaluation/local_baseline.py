from datetime import datetime, timezone
import json
from math import isclose
from pathlib import Path
from statistics import mean
from time import perf_counter

from supplychain_copilot.agent.workflow import prepare_disruption_evidence


ROOT = Path(__file__).resolve().parents[3]
DEFAULT_DATASET = ROOT / "eval" / "datasets" / "local_baseline.json"
DEFAULT_OUTPUT = ROOT / "eval" / "results" / "local-baseline.json"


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
        latency_ms = (perf_counter() - started) * 1000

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
            "Quality checks cover arithmetic and expected citation retrieval, "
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
    report = run_evaluation()
    print(json.dumps(report["summary"], indent=2))
    print(f"Detailed local results: {DEFAULT_OUTPUT}")


if __name__ == "__main__":
    main()