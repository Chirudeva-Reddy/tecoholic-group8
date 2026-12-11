import pytest
from fastapi.testclient import TestClient

from supplychain_copilot.api.web import app


client = TestClient(app)

FROZEN_POULTRY = {
    "product": "PRD-027",
    "question": "Jebel Ali congestion: should we reroute to Khalifa Port?",
    "delay": 7,
    "safety_stock": 0,
}


def test_products_lists_every_synthetic_sku():
    response = client.get("/api/products")

    assert response.status_code == 200
    ids = [product["id"] for product in response.json()]
    assert ids == [f"PRD-{n:03d}" for n in range(1, 36)]


def test_evidence_keeps_existing_fields_and_names_missing_inputs():
    response = client.post("/api/evidence", json=FROZEN_POULTRY)

    assert response.status_code == 200
    body = response.json()
    assert body["inventory"] == {
        "days_until_stockout": 6,
        "stock_at_arrival": 0,
        "shortage_units": 15,
    }
    assert body["passages"][0]["citation"] == "uae_import_operations_guidance.pdf, p. 3"

    uae = body["uae"]
    assert uae["tariff"] is None
    assert uae["port_options"] is None
    assert uae["missing_inputs"] == ["cif_value_aed", "remaining_transit_days", "teu"]
    # Ramadan demand is 15 x 1.5 = 22.5 a day: 90 units last 4 days.
    assert uae["ramadan_demand_multiplier"] == 1.5
    assert uae["ramadan_daily_demand"] == 22.5
    assert uae["ramadan_inventory"]["days_until_stockout"] == 4
    assert uae["ramadan_inventory"]["shortage_units"] == pytest.approx(67.5)
    assert [b["component"] for b in uae["clearance_benchmarks"]] == ["customs", "timeliness"]
    assert "not Jebel Ali alone" in uae["container_throughput"]["scope"]


def test_evidence_with_shipment_facts_returns_tariff_and_port_options():
    response = client.post(
        "/api/evidence",
        json={**FROZEN_POULTRY, "cif_value_aed": 85000, "remaining_transit_days": 3, "teu": 2},
    )

    assert response.status_code == 200
    uae = response.json()["uae"]
    assert uae["tariff"]["duty_at_simple_mean"] == 3493.5
    assert uae["tariff"]["duty_at_weighted_mean"] == 2235.5
    options = {option["option_id"]: option for option in uae["port_options"]}
    assert options["JEA"]["eta_days"] == 12.5
    assert options["KHP"]["eta_days"] == 6.5
    assert options["KHP"]["extra_cost_aed"] == 1800
    assert options["KHP"]["stockout_gap_days"] == 0.5
    assert options["DWC"]["extra_cost_aed"] is None
    assert uae["missing_inputs"] == ["cargo_weight_kg"]


def test_evidence_with_hormuz_closed_rules_out_gulf_ports():
    response = client.post(
        "/api/evidence",
        json={
            **FROZEN_POULTRY,
            "delay": 0,
            "remaining_transit_days": 5,
            "teu": 1,
            "cargo_weight_kg": 8000,
            "hormuz_closed": True,
        },
    )

    uae = response.json()["uae"]
    closed = {o["option_id"] for o in uae["port_options"] if not o["available"]}
    assert closed == {"JEA", "KHP"}
    assert uae["port_options"][0]["option_id"] == "DWC"
    assert uae["port_options"][0]["extra_cost_aed"] == 72000
    assert uae["missing_inputs"] == ["cif_value_aed"]


@pytest.mark.parametrize(
    "field",
    ["cif_value_aed", "remaining_transit_days", "teu", "cargo_weight_kg"],
)
def test_evidence_rejects_negative_shipment_facts(field):
    response = client.post("/api/evidence", json={**FROZEN_POULTRY, field: -1})

    assert response.status_code == 422


def test_evidence_for_unknown_product_is_404():
    response = client.post("/api/evidence", json={**FROZEN_POULTRY, "product": "PRD-999"})

    assert response.status_code == 404
