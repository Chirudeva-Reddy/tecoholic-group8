from dataclasses import dataclass
import os
from pathlib import Path

from dotenv import load_dotenv
from opentelemetry.trace import SpanKind

from supplychain_copilot.guardrails.injection import screen_passages
from supplychain_copilot.guardrails.prompt_shields import shield_passages
from supplychain_copilot.observability.tracing import trace_operation
from supplychain_copilot.rag.azure_search import retrieve_hybrid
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
from supplychain_copilot.tools.uae_benchmarks import (
    DEFAULT_LPI_FILE,
    DEFAULT_PORT_FILE,
    DEFAULT_TRADE_FILE,
    ContainerThroughput,
    LpiComponentBenchmark,
    PortOption,
    TariffSensitivity,
    calculate_tariff_sensitivity,
    clearance_benchmark,
    compare_port_alternatives,
    uae_container_throughput,
)


@dataclass(frozen=True)
class DisruptionEvidence:
    inventory_item: InventoryItem
    inventory: InventoryRisk
    policy_passages: tuple[RetrievedPassage, ...]
    supplier_matches: tuple[Supplier, ...]
    caveats: tuple[str, ...]
    rejected_passages: tuple[RetrievedPassage, ...] = ()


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

    with trace_operation("masar.stage.inventory", SpanKind.INTERNAL):
        inventory = calculate_inventory_risk(
            current_stock=item.quantity,
            daily_demand=item.average_daily_demand,
            arrival_delay_days=arrival_delay_days,
            safety_stock=safety_stock,
        )

    load_dotenv()
    retrieval_mode = os.getenv("MASAR_RETRIEVAL", "local")
    query = f"{question} {item.product_name}"
    with trace_operation("masar.stage.retrieval", SpanKind.INTERNAL):
        if retrieval_mode == "local":
            passages = retrieve(query=query, chunks=load_document_chunks(), top_k=top_k)
        elif retrieval_mode == "azure":
            passages = retrieve_hybrid(query, top_k)
        else:
            raise ValueError("MASAR_RETRIEVAL must be local or azure")
    with trace_operation("masar.stage.screening", SpanKind.INTERNAL):
        safe_passages, rejected_passages = screen_passages(tuple(passages))
        shields_mode = os.getenv("MASAR_PROMPT_SHIELDS", "local")
        if shields_mode == "azure":
            safe_passages, azure_rejected = shield_passages(question, safe_passages)
            rejected_passages += azure_rejected
        elif shields_mode != "local":
            raise ValueError("MASAR_PROMPT_SHIELDS must be local or azure")
    suppliers = find_suppliers_for_product(item.product_name, supplier_file)

    return DisruptionEvidence(
        inventory_item=item,
        inventory=inventory,
        policy_passages=safe_passages,
        supplier_matches=tuple(suppliers),
        caveats=(
            f"Inventory values are from {item.as_of_date.isoformat()}; "
            "confirm they are still current.",
            "Quantity and demand are treated as the same generic units.",
            "Supplier listings do not confirm current stock, price, or lead time.",
            "The user must contact suppliers and approve any action.",
            "Only retrieved passages support policy or contract claims.",
        ),
        rejected_passages=rejected_passages,
    )


@dataclass(frozen=True)
class UaeContext:
    ramadan_demand_multiplier: float
    ramadan_daily_demand: float
    ramadan_inventory: InventoryRisk
    clearance_benchmarks: tuple[LpiComponentBenchmark, ...]
    container_throughput: ContainerThroughput
    tariff: TariffSensitivity | None
    port_options: tuple[PortOption, ...] | None
    missing_inputs: tuple[str, ...]


def prepare_uae_context(
    *,
    item: InventoryItem,
    arrival_delay_days: float,
    safety_stock: float = 0,
    cif_value_aed: float | None = None,
    remaining_transit_days: float | None = None,
    teu: float | None = None,
    cargo_weight_kg: float | None = None,
    hormuz_closed: bool = False,
    lpi_file: str | Path = DEFAULT_LPI_FILE,
    trade_file: str | Path = DEFAULT_TRADE_FILE,
    port_file: str | Path = DEFAULT_PORT_FILE,
) -> UaeContext:
    """Compute UAE-specific evidence for a product with the deterministic tools.

    arrival_delay_days is treated as the delay to the planned Jebel Ali
    arrival. Tariff sensitivity needs a CIF value; port comparison needs the
    remaining transit days and TEU. Any input not given is listed in
    missing_inputs instead of being assumed.
    """
    missing: list[str] = []

    tariff = None
    if cif_value_aed is None:
        missing.append("cif_value_aed")
    else:
        tariff = calculate_tariff_sensitivity(cif_value_aed, path=trade_file)

    port_options = None
    if remaining_transit_days is None:
        missing.append("remaining_transit_days")
    if teu is None:
        missing.append("teu")
    if remaining_transit_days is not None and teu is not None:
        port_options = tuple(
            compare_port_alternatives(
                remaining_transit_days=remaining_transit_days,
                jebel_ali_delay_days=arrival_delay_days,
                teu=teu,
                cargo_weight_kg=cargo_weight_kg,
                days_of_cover=item.days_of_cover,
                hormuz_closed=hormuz_closed,
                path=port_file,
            )
        )
        for option in port_options:
            missing.extend(i for i in option.missing_inputs if i not in missing)

    return UaeContext(
        ramadan_demand_multiplier=item.ramadan_demand_multiplier,
        ramadan_daily_demand=item.ramadan_daily_demand,
        ramadan_inventory=calculate_inventory_risk(
            current_stock=item.quantity,
            daily_demand=item.ramadan_daily_demand,
            arrival_delay_days=arrival_delay_days,
            safety_stock=safety_stock,
        ),
        clearance_benchmarks=clearance_benchmark(path=lpi_file),
        container_throughput=uae_container_throughput(path=trade_file),
        tariff=tariff,
        port_options=port_options,
        missing_inputs=tuple(missing),
    )
