"""Evaluate live hybrid retrieval against the repository's expected citations."""

from datetime import datetime, timezone
import json
from pathlib import Path
from statistics import mean
from time import perf_counter

from supplychain_copilot.evaluation.local_baseline import DATASETS
from supplychain_copilot.guardrails.injection import screen_passages
from supplychain_copilot.guardrails.prompt_shields import shield_passages
from supplychain_copilot.rag.azure_search import retrieve_hybrid
from supplychain_copilot.tools.inventory_data import find_inventory_item


ROOT = Path(__file__).resolve().parents[3]
OUTPUT = ROOT / "eval" / "results" / "azure-retrieval.json"


def evaluate() -> dict:
    """Check expected citations and record latency, without claiming answer quality or cost."""
    results = []
    for dataset_path, _ in DATASETS:
        dataset = json.loads(dataset_path.read_text(encoding="utf-8"))
        for scenario in dataset["scenarios"]:
            item = find_inventory_item(scenario["product"])
            if item is None:
                raise LookupError(f"Unknown evaluation product: {scenario['product']}")
            question = scenario["question"]
            started = perf_counter()
            passages = retrieve_hybrid(f"{question} {item.product_name}", 5)
            safe, local_rejected = screen_passages(tuple(passages))
            safe, azure_rejected = shield_passages(question, safe)
            actual = {passage.citation for passage in safe}
            expected = set(scenario["expected_citations"])
            results.append(
                {
                    "scenario_id": scenario["id"],
                    "expected_citations_found": expected.issubset(actual),
                    "missing_citations": sorted(expected - actual),
                    "rejected_passage_count": len(local_rejected) + len(azure_rejected),
                    "latency_ms": round((perf_counter() - started) * 1000, 2),
                }
            )
    if not results:
        raise ValueError("Evaluation datasets contain no scenarios")
    return {
        "run_at_utc": datetime.now(timezone.utc).isoformat(),
        "scope": "Azure retrieval and passage screening; no generated-answer assessment",
        "scenario_count": len(results),
        "citation_recall_at_5": sum(r["expected_citations_found"] for r in results)
        / len(results),
        "mean_latency_ms": round(mean(r["latency_ms"] for r in results), 2),
        "cost_usd": None,
        "cost_note": "Not measured; check Azure usage and billing for actual cost.",
        "results": results,
    }


def main() -> None:
    report = evaluate()
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(
        json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    print(
        json.dumps(
            {key: value for key, value in report.items() if key != "results"}, indent=2
        )
    )


if __name__ == "__main__":
    main()
