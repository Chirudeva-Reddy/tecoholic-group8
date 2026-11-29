from supplychain_copilot.agent import sourcing
from supplychain_copilot.tools.suppliers import Supplier


def test_alternative_lookup_excludes_exact_current_supplier(monkeypatch):
    suppliers = [
        Supplier(
            name="Current Supplier",
            address="Synthetic address",
            phone="SYNTHETIC",
            email="current@example.invalid",
            products=("Chicken",),
        ),
        Supplier(
            name="Alternative Supplier",
            address="Synthetic address",
            phone="SYNTHETIC",
            email="alternative@example.invalid",
            products=("Chicken",),
        ),
    ]
    monkeypatch.setattr(
        sourcing,
        "find_suppliers_for_product",
        lambda product, supplier_file: suppliers,
    )

    alternatives = sourcing.find_alternative_suppliers(
        "Chicken",
        " current   supplier ",
        "unused.xlsx",
    )

    assert [supplier.name for supplier in alternatives] == [
        "Alternative Supplier"
    ]