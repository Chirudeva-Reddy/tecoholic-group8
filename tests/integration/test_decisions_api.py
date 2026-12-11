"""Exercise decision records with the real tools, store and PDF export."""

import json
from io import BytesIO
from types import SimpleNamespace

import pytest
from fastapi.testclient import TestClient
from pypdf import PdfReader

from supplychain_copilot.agent import planner
from supplychain_copilot.api import decisions
from supplychain_copilot.api.web import app

CONTRACT = {
    "bl_number": "SYNTHETIC-1",
    "incoterm": "CIF",
    "free_time_days": 1,
    "demurrage_aed_per_container_day": 100,
    "contract_value_aed": 20000,
    "required_delivery": "2026-10-12",
    "grace_days": 0,
    "penalty_rate_per_day": 0.01,
    "penalty_cap_rate": 0.1,
    "force_majeure_events": [],
    "disruption_cause": "port congestion",
}
FACTS = {
    "question": "Jebel Ali shipment delay: should we reroute to Khor Fakkan?",
    "product": "PRD-011",
    "decision_date": "2026-10-07",
    "original_eta": "2026-10-10",
    "reported_delay_days": 5,
    "safety_stock": 0,
    "hormuz_closed": False,
    "containers_40ft": 2,
    "cargo_weight_kg": 8000,
    "cif_value_aed": 10000,
    "clearance": "mainland",
    "contract": CONTRACT,
}


@pytest.fixture
def client(monkeypatch, tmp_path):
    """Use a private store and the local retrieval and screening modes."""
    monkeypatch.setenv("MASAR_DECISIONS_DB", str(tmp_path / "decisions.db"))
    monkeypatch.setenv("MASAR_RETRIEVAL", "local")
    monkeypatch.setenv("MASAR_PROMPT_SHIELDS", "local")
    monkeypatch.setattr(decisions, "read_foundry_settings", lambda: None)
    with TestClient(app) as test_client:
        yield test_client


def _call(name, **arguments):
    return SimpleNamespace(
        type="function_call",
        call_id=name,
        name=name,
        arguments=json.dumps(arguments),
    )


def _foundry(monkeypatch, *plans, option="khor_fakkan"):
    """Replay a model that reads an option and every passage, then returns plans."""
    remaining = iter(plans)

    def generate(*, instructions, input_text, max_output_tokens, **options):
        if options["tool_choice"] == "required":
            passages = json.loads(input_text[0]["content"])["passages"]
            calls = [_call("read_passage", citation=c) for c in passages]
            output = [_call("get_option", option_id=option), *calls]
            return SimpleNamespace(status="completed", output=output, output_text="")
        plan = next(remaining)
        return SimpleNamespace(
            status="completed", output=[], output_text=json.dumps(plan)
        )

    monkeypatch.setattr(planner, "generate_foundry_response", generate)


def _plan(citation, action="Review the Khor Fakkan diversion.", **step):
    return {
        "summary": "Compare the diversion with waiting.",
        "recommendations": [
            {
                "action": action,
                "rationale": "It arrives earlier.",
                "option_id": "khor_fakkan",
                "citations": [citation],
                **step,
            },
            {
                "action": "راجع شروط العقد قبل 2026-10-12.",
                "rationale": "العقد يحدد الموعد.",
                "option_id": None,
                "citations": [],
            },
        ],
    }


def _pdf_text(response):
    assert response.status_code == 200, response.text
    assert response.headers["content-type"] == "application/pdf"
    pages = PdfReader(BytesIO(response.content)).pages
    return "\n".join(page.extract_text() for page in pages)


def test_snapshot_joins_every_calculation_and_is_never_rewritten(client, monkeypatch):
    created = client.post("/api/decisions", json=FACTS)
    assert created.status_code == 201
    snapshot = created.json()["snapshot"]
    options = {o["corridor"]["corridor_id"]: o for o in snapshot["options"]}
    assert snapshot["revised_eta"] == "2026-10-15"
    assert snapshot["days_until_revised_eta"] == 8
    assert options["khor_fakkan"]["corridor"]["extra_cost_aed"] == 5600
    assert options["khor_fakkan"]["contract_exposure"]["penalty_aed"] == 200
    assert options["dwc_sea_air"]["corridor"]["extra_cost_aed"] == 72000
    assert snapshot["missing_inputs"] == []
    assert "contract_penalty" in snapshot["escalation_reasons"]

    _foundry(monkeypatch, _plan(snapshot["passages"][0]["citation"]))
    path = f"/api/decisions/{snapshot['id']}"
    planned = client.post(f"{path}/plan", json={"language": "en"}).json()
    assert planned["snapshot"] == snapshot
    assert client.get(path).json() == planned


def test_missing_facts_are_listed_and_never_costed(client):
    facts = {
        key: value
        for key, value in FACTS.items()
        if key
        not in {"containers_40ft", "cargo_weight_kg", "cif_value_aed", "contract"}
    }
    snapshot = client.post("/api/decisions", json=facts).json()["snapshot"]
    assert set(snapshot["missing_inputs"]) == {
        "containers_40ft",
        "cargo_weight_kg",
        "cif_value_aed",
        "contract",
    }
    for option in snapshot["options"]:
        assert option["contract_exposure"] is None
        assert option["landed_cost"] is None
        if option["corridor"]["corridor_id"] != "jebel_ali_wait":
            assert option["corridor"]["extra_cost_aed"] is None


def test_safety_stock_is_part_of_every_shortage(client):
    base = client.post("/api/decisions", json=FACTS).json()["snapshot"]
    safe = client.post("/api/decisions", json={**FACTS, "safety_stock": 7}).json()
    for before, after in zip(base["options"], safe["snapshot"]["options"], strict=True):
        if before["corridor"]["shortage_units"] > 0:
            assert (
                after["corridor"]["shortage_units"]
                == before["corridor"]["shortage_units"] + 7
            )


def test_past_revised_eta_and_unknown_facts_are_rejected(client):
    past = client.post("/api/decisions", json={**FACTS, "decision_date": "2026-10-20"})
    assert past.status_code == 422
    assert past.json()["detail"] == {"missing_inputs": ["revised_eta"]}
    assert (
        client.post("/api/decisions", json={**FACTS, "owner": "x"}).status_code == 422
    )
    missing = {k: v for k, v in FACTS.items() if k != "hormuz_closed"}
    assert client.post("/api/decisions", json=missing).status_code == 422
    far = {"decision_date": "9999-12-30", "original_eta": "9999-12-30"}
    assert client.post("/api/decisions", json={**FACTS, **far}).status_code == 422
    unknown = client.post("/api/decisions", json={**FACTS, "product": "PRD-999"})
    assert unknown.status_code == 404


def test_closed_hormuz_option_cannot_be_recommended(client, monkeypatch):
    snapshot = client.post("/api/decisions", json={**FACTS, "hormuz_closed": True})
    snapshot = snapshot.json()["snapshot"]
    options = {o["corridor"]["corridor_id"]: o["corridor"] for o in snapshot["options"]}
    assert not options["jebel_ali_wait"]["available"]
    assert not options["khalifa"]["available"]
    plan = _plan(snapshot["passages"][0]["citation"], option_id="khalifa")
    _foundry(monkeypatch, plan, plan, option="khalifa")
    response = client.post(
        f"/api/decisions/{snapshot['id']}/plan", json={"language": "en"}
    )
    assert response.status_code == 502


def test_no_evidence_blocks_planning_but_not_export(client, monkeypatch):
    from supplychain_copilot.agent import workflow

    monkeypatch.setattr(workflow, "load_document_chunks", lambda: [])
    facts = {**FACTS, "cif_value_aed": None}
    snapshot = client.post("/api/decisions", json=facts).json()["snapshot"]
    assert "no_policy_evidence" in snapshot["escalation_reasons"]
    path = f"/api/decisions/{snapshot['id']}"
    assert client.post(f"{path}/plan", json={"language": "en"}).status_code == 409
    text = _pdf_text(client.get(f"{path}/brief.pdf", params={"language": "en"}))
    assert "No policy or contract passage found" in text
    assert "No recommendations have been drafted" in text
    assert "Approved" not in text


def test_new_draft_never_inherits_reviews_and_stale_tabs_are_refused(
    client, monkeypatch
):
    snapshot = client.post("/api/decisions", json=FACTS).json()["snapshot"]
    path = f"/api/decisions/{snapshot['id']}"
    plan = _plan(snapshot["passages"][0]["citation"])
    _foundry(monkeypatch, plan, plan)
    first = client.post(f"{path}/plan", json={"language": "en"}).json()["plan"]
    old = first["recommendations"][0]["id"]
    reviewed = client.put(f"{path}/reviews/{old}", json={"decision": "approve"})
    assert reviewed.json()["reviews"][old]["decision"] == "approve"

    second = client.post(f"{path}/plan", json={"language": "en"}).json()
    assert second["reviews"] == {}
    stale = client.put(f"{path}/reviews/{old}", json={"decision": "hold"})
    assert stale.status_code == 409
    export = {"language": "en", "plan_id": first["id"]}
    assert client.get(f"{path}/brief.pdf", params=export).status_code == 409


def test_pdf_shows_partial_then_full_review_in_both_languages(client, monkeypatch):
    snapshot = client.post("/api/decisions", json=FACTS).json()["snapshot"]
    path = f"/api/decisions/{snapshot['id']}"
    citation = snapshot["passages"][0]["citation"]
    _foundry(monkeypatch, _plan(citation))
    plan = client.post(f"{path}/plan", json={"language": "en"}).json()["plan"]
    first, second = (step["id"] for step in plan["recommendations"])
    export = {"language": "en", "plan_id": plan["id"]}

    client.put(f"{path}/reviews/{first}", json={"decision": "approve"})
    partial = _pdf_text(client.get(f"{path}/brief.pdf", params=export))
    assert partial.count("Approved for manual execution") == 1
    assert partial.count("Pending review") == 1
    assert f"[{citation}]" in partial
    assert "5,600" in partial
    assert "Synthetic data" in partial

    review = {"decision": "hold", "reason": "Waiting for legal"}
    client.put(f"{path}/reviews/{second}", json=review)
    full = _pdf_text(client.get(f"{path}/brief.pdf", params=export))
    assert "Pending review" not in full
    assert "Waiting for legal" in full

    arabic = client.get(f"{path}/brief.pdf", params={**export, "language": "ar"})
    text = _pdf_text(arabic)
    assert "5,600" in text
    assert "2026-10-12" not in text  # Arabic lines spell the month out.
    assert "�" not in text


def test_pdf_survives_unbroken_mixed_script_and_unsupported_text(client):
    question = "Delay " + "x" * 900 + " 🚢 船舶 <b>%s</b> شحنة (متأخرة) 2026-13-45"
    created = client.post("/api/decisions", json={**FACTS, "question": question})
    path = f"/api/decisions/{created.json()['snapshot']['id']}/brief.pdf"
    for language in ("en", "ar"):
        assert "5,600" in _pdf_text(client.get(path, params={"language": language}))
