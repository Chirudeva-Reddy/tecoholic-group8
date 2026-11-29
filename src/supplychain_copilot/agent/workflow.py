from dataclasses import dataclass
from pathlib import Path

from supplychain_copilot.rag.documents import load_document_chunks
from supplychain_copilot.rag.retrieval import RetrievedPassage, retrieve
from supplychain_copilot.tools.inventory import (
    InventoryRisk,
    calculate_inventory_risk,
)
from supplychain_copilot.tools.inventory_data import (
    DEFAULT_INVENTORY_FILE,
    InventoryItem,
    find_inventory_item,
)
from supplychain_copilot.tools.suppliers import (
    DEFAULT_SUPPLIER_FILE,
    Supplier,
    find_suppliers_for_product,
)


@dataclass(frozen=True)
class DisruptionEvidence:
    inventory_item: InventoryItem
    inventory: InventoryRisk
    policy_passages: tuple[RetrievedPassage, ...]
    supplier_matches: tuple[Supplier, ...]
    caveats: tuple[str, ...]


def prepare_disruption_evidence(
    *,
    question: str,
    product: str,
    arrival_delay_days: float,
    safety_stock: float = 0,
    top_k: int = 3,
    inventory_file: str | Path = DEFAULT_INVENTORY_FILE,
    supplier_file: str | Path = DEFAULT_SUPPLIER_FILE,
) -> DisruptionEvidence:
    """Gather inventory, cited passages, and product-matching suppliers."""
    if not question.strip():
        raise ValueError("question must not be empty")

    item = find_inventory_item(product, inventory_file)
    if item is None:
        raise LookupError(f"No inventory row found for product: {product}")

    inventory = calculate_inventory_risk(
        current_stock=item.quantity,
        daily_demand=item.average_daily_demand,
        arrival_delay_days=arrival_delay_days,
        safety_stock=safety_stock,
    )

    passages = retrieve(
        query=f"{question} {item.product_name}",
        chunks=load_document_chunks(),
        top_k=top_k,
    )
    suppliers = find_suppliers_for_product(item.product_name, supplier_file)

    return DisruptionEvidence(
        inventory_item=item,
        inventory=inventory,
        policy_passages=tuple(passages),
        supplier_matches=tuple(suppliers),
        caveats=(
            f"Inventory values are from {item.as_of_date.isoformat()}; "
            "confirm they are still current.",
            "Quantity and demand are treated as the same generic units.",
            "Supplier listings do not confirm current stock, price, or lead time.",
            "The user must contact suppliers and approve any action.",
            "Only retrieved passages support policy or contract claims.",
        ),
    )