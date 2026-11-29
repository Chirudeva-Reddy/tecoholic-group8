import argparse

from supplychain_copilot.agent.workflow import (
    DisruptionEvidence,
    prepare_disruption_evidence,
)


def format_report(evidence: DisruptionEvidence) -> str:
    item = evidence.inventory_item
    risk = evidence.inventory
    lines = [
        "SUPPLY-CHAIN DISRUPTION EVIDENCE (local baseline)",
        "",
        f"Product: {item.product_name} ({item.product_id})",
        f"Inventory snapshot date: {item.as_of_date.isoformat()}",
        f"Current stock: {item.quantity:g} generic units",
        f"Average daily demand: {item.average_daily_demand:g} generic units/day",
        f"Estimated days of cover: {risk.days_until_stockout:.2f}",
        f"Estimated stock at shipment arrival: {risk.stock_at_arrival:g} generic units",
        f"Estimated shortage by arrival: {risk.shortage_units:g} generic units",
        "",
        "Retrieved policy / contract passages:",
    ]

    if evidence.policy_passages:
        for passage in evidence.policy_passages:
            lines.append(f"- [{passage.citation}] {passage.text}")
    else:
        lines.append("- No matching passages found; do not make policy claims.")

    lines.extend(["", "Supplier directory matches:"])
    if evidence.supplier_matches:
        for supplier in evidence.supplier_matches:
            lines.extend(
                [
                    f"- {supplier.name}",
                    f"  Address: {supplier.address}",
                    f"  Phone: {supplier.phone}",
                    f"  Email: {supplier.email}",
                    f"  Listed products: {', '.join(supplier.products)}",
                ]
            )
    else:
        lines.append("- No supplier listing matched this product.")

    lines.extend(["", "Important limitations:"])
    lines.extend(f"- {caveat}" for caveat in evidence.caveats)
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(
        description="Run the local supply-chain disruption evidence workflow."
    )
    parser.add_argument(
        "--product",
        required=True,
        help="Product ID or exact product name from inventory.xlsx",
    )
    parser.add_argument(
        "--delay-days",
        required=True,
        type=float,
        help="Expected shipment delay in days",
    )
    parser.add_argument(
        "--question",
        help="Question to use for policy and contract retrieval",
    )
    parser.add_argument(
        "--safety-stock",
        type=float,
        default=0,
        help="Optional safety-stock threshold in generic units",
    )
    parser.add_argument("--top-k", type=int, default=3)

    args = parser.parse_args(argv)
    question = args.question or (
        f"{args.product} shipment delayed by {args.delay_days:g} days. "
        "What recovery actions should be considered?"
    )

    evidence = prepare_disruption_evidence(
        question=question,
        product=args.product,
        arrival_delay_days=args.delay_days,
        safety_stock=args.safety_stock,
        top_k=args.top_k,
    )
    print(format_report(evidence))


if __name__ == "__main__":
    main()