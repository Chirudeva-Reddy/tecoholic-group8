import logging
import re

from supplychain_copilot.agent.respond import answer_disruption
from supplychain_copilot.agent.sourcing import answer_supplier_sourcing
from supplychain_copilot.tools.inventory_data import InventoryItem, load_inventory
from supplychain_copilot.tools.suppliers import Supplier, load_suppliers


NUMBER_WORDS = {
    "one": 1,
    "two": 2,
    "three": 3,
    "four": 4,
    "five": 5,
    "six": 6,
    "seven": 7,
    "eight": 8,
    "nine": 9,
    "ten": 10,
    "eleven": 11,
    "twelve": 12,
    "fifteen": 15,
    "twenty": 20,
    "thirty": 30,
}

DELAY_PATTERN = re.compile(
    r"\b(?P<value>\d+(?:\.\d+)?|"
    + "|".join(NUMBER_WORDS)
    + r")\s*-?\s*days?\b",
    re.IGNORECASE,
)

SUPPLIER_INTENT_TERMS = (
    "supplier",
    "contract",
    "profit",
    "profitable",
    "cheaper",
    "alternative",
    "renew",
    "expir",
    "quotation",
    "quote",
    "switch",
)

END_MESSAGES = {
    "no",
    "nope",
    "no thanks",
    "no thank you",
    "nothing else",
    "that's all",
    "thats all",
    "all done",
    "goodbye",
    "bye",
    "exit",
    "quit",
}

YES_MESSAGES = {"yes", "yeah", "yep", "sure", "okay", "ok"}


def _normalise(value: str) -> str:
    return " ".join(value.casefold().split())


def find_product_id(text: str, inventory: list[InventoryItem]) -> str | None:
    matches: dict[str, InventoryItem] = {}
    folded_text = text.casefold()

    for item in inventory:
        for label in (item.product_id, item.product_name):
            pattern = rf"(?<!\w){re.escape(label.casefold())}(?!\w)"
            if re.search(pattern, folded_text):
                matches[item.product_id] = item

    if len(matches) > 1:
        raise ValueError("Please specify only one inventory product.")
    if not matches:
        return None
    return next(iter(matches))


def find_supplier_product(text: str, suppliers: list[Supplier]) -> str | None:
    products = {
        product
        for supplier in suppliers
        for product in supplier.products
    }
    folded_text = text.casefold()
    matches = [
        product
        for product in products
        if re.search(
            rf"(?<!\w){re.escape(product.casefold())}(?!\w)",
            folded_text,
        )
    ]

    if not matches:
        return None

    longest = max(len(_normalise(product)) for product in matches)
    most_specific = [
        product for product in matches
        if len(_normalise(product)) == longest
    ]
    if len(most_specific) > 1:
        raise ValueError(
            "Please specify one exact product name from the supplier sheet."
        )
    return most_specific[0]


def find_delay_days(
    text: str,
    *,
    allow_bare_number: bool = False,
) -> float | None:
    values: set[float] = set()

    for value in DELAY_PATTERN.findall(text):
        normalized = value.casefold()
        number = (
            NUMBER_WORDS[normalized]
            if normalized in NUMBER_WORDS
            else float(value)
        )
        values.add(float(number))

    if not values and allow_bare_number and re.fullmatch(
        r"\s*\d+(?:\.\d+)?\s*", text
    ):
        values.add(float(text.strip()))

    if len(values) > 1:
        raise ValueError("Please clarify one expected shipment delay in days.")
    if not values:
        return None

    delay = next(iter(values))
    if delay < 0:
        raise ValueError("Shipment delay cannot be negative.")
    return delay


def is_supplier_request(text: str) -> bool:
    folded_text = text.casefold()
    return any(term in folded_text for term in SUPPLIER_INTENT_TERMS)


def extract_current_supplier(text: str) -> str | None:
    match = re.search(
        r"\b(?:current|existing)\s+"
        r"(?:[a-z][a-z0-9&.-]*\s+)?supplier\s+(?:is|:)\s*"
        r"([^,.;!?]+)",
        text,
        re.IGNORECASE,
    )
    return match.group(1).strip() if match else None


def is_end_message(text: str) -> bool:
    normalized = re.sub(r"[^\w\s']", "", text.casefold()).strip()
    return normalized in END_MESSAGES


def _read_line() -> str | None:
    try:
        return input("You: ").strip()
    except (EOFError, KeyboardInterrupt):
        return None


def _farewell() -> None:
    print(
        "Supply Chain AI Agent: OK, if you have any more concerns, "
        "please let me know. Hope you have a great day!"
    )


def _ask_product_for_supplier_query(
    initial_text: str,
    suppliers: list[Supplier],
) -> tuple[str | None, list[str]]:
    messages = [initial_text]
    while True:
        try:
            product = find_supplier_product(" ".join(messages), suppliers)
        except ValueError as error:
            print(f"Supply Chain AI Agent: {error}")
            product = None

        if product:
            return product, messages

        print(
            "Supply Chain AI Agent: Which exact product from the supplier "
            "sheet are you asking about?"
        )
        text = _read_line()
        if text is None or is_end_message(text):
            return None, messages
        if text:
            messages.append(text)


def _answer_supplier_request(
    question: str,
    product: str,
    suppliers: list[Supplier],
    history: list[dict[str, str]] | None = None,
) -> str:
    current_supplier = extract_current_supplier(question)
    return answer_supplier_sourcing(
        question=question,
        product=product,
        current_supplier=current_supplier,
        conversation_history=history,
    )


def _chat_about_request(
    *,
    mode: str,
    product: str,
    question: str,
    delay_days: float | None,
) -> None:
    try:
        if mode == "supplier":
            answer = _answer_supplier_request(question, product, load_suppliers())
        else:
            assert delay_days is not None
            answer = answer_disruption(
                question=question,
                product=product,
                arrival_delay_days=delay_days,
            )
    except (LookupError, ValueError, RuntimeError) as error:
        print(f"Supply Chain AI Agent: I couldn't prepare a reliable answer: {error}")
        return

    print(f"\nSupply Chain AI Agent: {answer}")
    history = [
        {"role": "user", "content": question},
        {"role": "assistant", "content": answer},
    ]

    while True:
        print("\nSupply Chain AI Agent: Do you have any other concerns?")
        text = _read_line()
        if text is None or is_end_message(text):
            _farewell()
            return
        if not text:
            continue
        if text.casefold() in YES_MESSAGES:
            print(
                "Supply Chain AI Agent: Sure—what would you like to know "
                "about this product?"
            )
            continue

        try:
            if mode == "supplier":
                mentioned_product = find_supplier_product(text, load_suppliers())
                if mentioned_product and _normalise(mentioned_product) != _normalise(product):
                    print(
                        "Supply Chain AI Agent: This chat covers one product. "
                        "Start a new chat for another product."
                    )
                    continue
                answer = _answer_supplier_request(
                    text,
                    product,
                    load_suppliers(),
                    history,
                )
            else:
                inventory = load_inventory()
                mentioned_id = find_product_id(text, inventory)
                if mentioned_id and _normalise(mentioned_id) != _normalise(product):
                    print(
                        "Supply Chain AI Agent: This chat covers one product. "
                        "Start a new chat for another product."
                    )
                    continue
                assert delay_days is not None
                answer = answer_disruption(
                    question=text,
                    product=product,
                    arrival_delay_days=delay_days,
                    conversation_history=history,
                )
        except (LookupError, ValueError, RuntimeError) as error:
            print(f"Supply Chain AI Agent: I couldn't prepare a reliable answer: {error}")
            continue

        print(f"\nSupply Chain AI Agent: {answer}")
        history.extend(
            [
                {"role": "user", "content": text},
                {"role": "assistant", "content": answer},
            ]
        )


def main() -> None:
    logging.basicConfig(level=logging.INFO)
    inventory = load_inventory()
    suppliers = load_suppliers()

    print(
        "Supply Chain AI Agent: Describe a shipment disruption or ask about "
        "supplier alternatives, contract expiry, or quotations."
    )

    while True:
        initial_text = _read_line()
        if initial_text is None or is_end_message(initial_text):
            _farewell()
            return
        if not initial_text:
            continue

        try:
            product_id = find_product_id(initial_text, inventory)
            delay_days = find_delay_days(initial_text)
        except ValueError as error:
            print(f"Supply Chain AI Agent: {error}")
            continue

        if product_id is not None and delay_days is not None:
            _chat_about_request(
                mode="disruption",
                product=product_id,
                question=initial_text,
                delay_days=delay_days,
            )
            return

        if is_supplier_request(initial_text):
            try:
                product = find_supplier_product(initial_text, suppliers)
            except ValueError as error:
                print(f"Supply Chain AI Agent: {error}")
                continue

            setup_messages = [initial_text]
            while product is None:
                print(
                    "Supply Chain AI Agent: Which exact product from the "
                    "supplier sheet are you asking about?"
                )
                clarification = _read_line()
                if clarification is None or is_end_message(clarification):
                    _farewell()
                    return
                if clarification:
                    setup_messages.append(clarification)
                try:
                    product = find_supplier_product(
                        " ".join(setup_messages),
                        suppliers,
                    )
                except ValueError as error:
                    print(f"Supply Chain AI Agent: {error}")
                    product = None

            _chat_about_request(
                mode="supplier",
                product=product,
                question=" ".join(setup_messages),
                delay_days=None,
            )
            return

        print(
            "Supply Chain AI Agent: I can help with a shipment delay "
            "(product plus delay in days) or a supplier/contract question "
            "(product listed in the supplier sheet)."
        )


if __name__ == "__main__":
    main()