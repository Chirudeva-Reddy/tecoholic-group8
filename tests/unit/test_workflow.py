from datetime import date

import pytest

from supplychain_copilot.agent import workflow
from supplychain_copilot.rag.documents import DocumentChunk
from supplychain_copilot.tools.inventory_data import InventoryItem
from supplychain_copilot.tools.suppliers import Supplier


def test_prepares_inventory_citations_and_supplier_matches(monkeypatch):
    item = InventoryItem(
        product_id="PRD-001",
        product_name="Fresh Milk",
        quantity=145,
        average_daily_demand=32,
        as_of_date=date(2026, 11, 29),
    )
    supplier = Supplier(
        name="Synthetic Supplier",
        address="Fictional address",
        phone="SYNTHETIC-NOT-A-REAL-NUMBER",
        email="demo@example.invalid",
        products=("Fresh Milk",),
    )
    chunk = DocumentChunk(
        source="policies.pdf",
        page_number=2,
        text="For delayed shipments, assess inventory risk and recovery options.",
    )

    monkeypatch.setattr(
        workflow,
        "find_inventory_item",
        lambda product, path: item,
    )
    monkeypatch.setattr(workflow, "load_document_chunks", lambda: [chunk])
    monkeypatch.setattr(
        workflow,
        "find_suppliers_for_product",
        lambda product, path: [supplier],
    )

    evidence = workflow.prepare_disruption_evidence(
        question="A shipment is delayed. What should we do?",
        product="PRD-001",
        arrival_delay_days=5,
    )

    assert evidence.inventory_item.product_name == "Fresh Milk"
    assert evidence.inventory.days_until_stockout == pytest.approx(145 / 32)
    assert evidence.inventory.shortage_units == pytest.approx(15)
    assert evidence.policy_passages[0].citation == "policies.pdf, p. 2"
    assert evidence.supplier_matches == (supplier,)
    assert any("generic units" in caveat for caveat in evidence.caveats)
    assert any("2026-11-29" in caveat for caveat in evidence.caveats)


def test_missing_inventory_product_raises_lookup_error(monkeypatch):
    monkeypatch.setattr(
        workflow,
        "find_inventory_item",
        lambda product, path: None,
    )

    with pytest.raises(LookupError, match="No inventory row found"):
        workflow.prepare_disruption_evidence(
            question="A shipment is delayed.",
            product="UNKNOWN-PRODUCT",
            arrival_delay_days=5,
        )


def test_empty_question_is_rejected():
    with pytest.raises(ValueError, match="question must not be empty"):
        workflow.prepare_disruption_evidence(
            question=" ",
            product="PRD-001",
            arrival_delay_days=5,
        )