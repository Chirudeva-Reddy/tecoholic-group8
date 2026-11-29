from datetime import date

from supplychain_copilot.agent.demo import format_report
from supplychain_copilot.agent.workflow import DisruptionEvidence
from supplychain_copilot.rag.retrieval import RetrievedPassage
from supplychain_copilot.tools.inventory import InventoryRisk
from supplychain_copilot.tools.inventory_data import InventoryItem
from supplychain_copilot.tools.suppliers import Supplier


def test_report_includes_citation_and_supplier_match():
    evidence = DisruptionEvidence(
        inventory_item=InventoryItem(
            product_id="PRD-001",
            product_name="Fresh Milk",
            quantity=145,
            average_daily_demand=32,
            as_of_date=date(2026, 11, 29),
        ),
        inventory=InventoryRisk(
            days_until_stockout=145 / 32,
            stock_at_arrival=0,
            shortage_units=15,
        ),
        policy_passages=(
            RetrievedPassage(
                source="policies.pdf",
                page_number=2,
                text="Assess inventory risk for delayed shipments.",
                score=1.0,
            ),
        ),
        supplier_matches=(
            Supplier(
                name="Synthetic Supplier",
                address="Fictional address",
                phone="SYNTHETIC-NOT-A-REAL-NUMBER",
                email="demo@example.invalid",
                products=("Fresh Milk",),
            ),
        ),
        caveats=("Confirm supplier availability directly.",),
    )

    report = format_report(evidence)

    assert "[policies.pdf, p. 2]" in report
    assert "Synthetic Supplier" in report
    assert "generic units" in report
    assert "Confirm supplier availability directly." in report


def test_report_explicitly_handles_no_matches():
    evidence = DisruptionEvidence(
        inventory_item=InventoryItem(
            product_id="PRD-002",
            product_name="Yogurt",
            quantity=110,
            average_daily_demand=18,
            as_of_date=date(2026, 11, 29),
        ),
        inventory=InventoryRisk(
            days_until_stockout=110 / 18,
            stock_at_arrival=20,
            shortage_units=0,
        ),
        policy_passages=(),
        supplier_matches=(),
        caveats=("No availability is confirmed.",),
    )

    report = format_report(evidence)

    assert "No matching passages found" in report
    assert "No supplier listing matched this product." in report