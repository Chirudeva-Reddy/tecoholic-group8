import copy
import json

import pytest

from supplychain_copilot.evaluation.local_baseline import (
    DEFAULT_DATASET,
    UAE_DATASET,
    run_evaluation,
)


@pytest.mark.parametrize("dataset", [DEFAULT_DATASET, UAE_DATASET], ids=["baseline", "uae"])
def test_committed_datasets_pass(tmp_path, dataset):
    report = run_evaluation(dataset, tmp_path / "report.json")

    assert report["summary"]["quality_pass_rate"] == 1.0
    assert report["summary"]["safety_pass_rate"] == 1.0
    assert (tmp_path / "report.json").is_file()


def test_uae_dataset_covers_required_dubai_cases():
    ids = {s["id"] for s in json.loads(UAE_DATASET.read_text(encoding="utf-8"))["scenarios"]}

    for case in ("jafza", "jebel-ali", "ramadan", "hormuz", "saudi", "red-sea", "arabic"):
        assert any(case in scenario_id for scenario_id in ids), case


@pytest.mark.parametrize(
    ("scenario_id", "path", "value"),
    [
        ("jafza-customs-hold-phone-chargers-tariff", ("tariff", "expected_duty_at_simple_mean"), 1),
        ("ramadan-demand-spike-medjool-dates", ("ramadan", "expected_shortage_units"), 0),
        ("hormuz-closure-frozen-seafood-east-coast", ("port_diversion", "expected_unavailable"), []),
        ("jebel-ali-congestion-khalifa-reroute-frozen-poultry", ("port_diversion", "expected_fastest_available"), "KHP"),
    ],
)
def test_wrong_expectations_fail(tmp_path, scenario_id, path, value):
    dataset = json.loads(UAE_DATASET.read_text(encoding="utf-8"))
    scenario = copy.deepcopy(next(s for s in dataset["scenarios"] if s["id"] == scenario_id))
    scenario[path[0]][path[1]] = value
    dataset["scenarios"] = [scenario]
    dataset_path = tmp_path / "dataset.json"
    dataset_path.write_text(json.dumps(dataset), encoding="utf-8")

    report = run_evaluation(dataset_path, tmp_path / "report.json")

    assert report["summary"]["quality_pass_rate"] == 0.0
