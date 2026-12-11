from datetime import date, datetime
from math import isfinite
from pathlib import Path

from openpyxl import load_workbook


REPOSITORY_ROOT = Path(__file__).resolve().parents[3]
DEFAULT_INVENTORY_FILE = (
    REPOSITORY_ROOT / "data" / "synthetic" / "inventory.xlsx"
)

REQUIRED_HEADERS = (
    "product id",
    "product name",
    "quantity",
    "average daily demand",
    "as of date",
)
RAMADAN_MULTIPLIER_HEADER = "ramadan demand multiplier"


class InventoryItem:
    def __init__(
        self,
        product_id: str,
        product_name: str,
        quantity: float,
        average_daily_demand: float,
        as_of_date: date,
        ramadan_demand_multiplier: float = 1.0,
    ) -> None:
        self.product_id = product_id
        self.product_name = product_name
        self.quantity = quantity
        self.average_daily_demand = average_daily_demand
        self.as_of_date = as_of_date
        self.ramadan_demand_multiplier = ramadan_demand_multiplier

    @property
    def days_of_cover(self) -> float:
        return self.quantity / self.average_daily_demand

    @property
    def ramadan_daily_demand(self) -> float:
        return self.average_daily_demand * self.ramadan_demand_multiplier


def _normalise(value: str) -> str:
    return " ".join(value.casefold().split())


def _read_number(value: object, field: str, row_number: int) -> float:
    if isinstance(value, bool):
        raise ValueError(f"Row {row_number}: {field} must be numeric")

    try:
        number = float(value)
    except (TypeError, ValueError) as error:
        raise ValueError(
            f"Row {row_number}: {field} must be numeric"
        ) from error

    if not isfinite(number) or number < 0:
        raise ValueError(
            f"Row {row_number}: {field} must be finite and non-negative"
        )
    if field in {"Average Daily Demand", "Ramadan Demand Multiplier"} and number == 0:
        raise ValueError(
            f"Row {row_number}: {field} must be greater than zero"
        )

    return number


def _read_date(value: object, row_number: int) -> date:
    if isinstance(value, datetime):
        return value.date()
    if isinstance(value, date):
        return value
    if isinstance(value, str):
        try:
            return date.fromisoformat(value.strip())
        except ValueError as error:
            raise ValueError(
                f"Row {row_number}: As of date must use YYYY-MM-DD format"
            ) from error
    raise ValueError(
        f"Row {row_number}: As of date must be an Excel date or YYYY-MM-DD text"
    )


def load_inventory(
    path: str | Path = DEFAULT_INVENTORY_FILE,
) -> list[InventoryItem]:
    """Load and validate product inventory from the Inventory worksheet."""
    source = Path(path)
    if not source.is_file():
        raise FileNotFoundError(f"Inventory workbook not found: {source}")

    workbook = load_workbook(source, read_only=True, data_only=True)
    try:
        sheet_name = next(
    (
        name
        for name in workbook.sheetnames
        if _normalise(name) == "inventory"
    ),
    None,
    )
        if sheet_name is not None:
            worksheet = workbook[sheet_name]
        elif len(workbook.worksheets) == 1:
            worksheet = workbook.worksheets[0]
        else:
            raise ValueError(
                "Workbook must contain an 'Inventory' worksheet "
                "or exactly one worksheet"
            )
        header_row = next(
            worksheet.iter_rows(min_row=1, max_row=1, values_only=True),
            (),
        )
        headers = [
            _normalise(str(value)) if value is not None else ""
            for value in header_row
        ]

        if len(headers) != len(set(headers)):
            raise ValueError("Inventory worksheet contains duplicate headers")

        missing_headers = [
            header for header in REQUIRED_HEADERS if header not in headers
        ]
        if missing_headers:
            raise ValueError(
                "Inventory worksheet is missing required headers: "
                + ", ".join(missing_headers)
            )

        indexes = {header: headers.index(header) for header in REQUIRED_HEADERS}
        multiplier_index = (
            headers.index(RAMADAN_MULTIPLIER_HEADER)
            if RAMADAN_MULTIPLIER_HEADER in headers
            else None
        )
        items: list[InventoryItem] = []
        seen_ids: set[str] = set()
        seen_names: set[str] = set()

        for row_number, row in enumerate(
            worksheet.iter_rows(min_row=2, values_only=True),
            start=2,
        ):
            values = {
                header: row[index] if index < len(row) else None
                for header, index in indexes.items()
            }
            if all(value is None or str(value).strip() == "" for value in values.values()):
                continue

            product_id = str(values["product id"] or "").strip()
            product_name = str(values["product name"] or "").strip()
            if not product_id or not product_name:
                raise ValueError(
                    f"Row {row_number}: Product Id and Product Name are required"
                )

            normalized_id = _normalise(product_id)
            normalized_name = _normalise(product_name)
            if normalized_id in seen_ids:
                raise ValueError(f"Row {row_number}: duplicate Product Id")
            if normalized_name in seen_names:
                raise ValueError(f"Row {row_number}: duplicate Product Name")
            seen_ids.add(normalized_id)
            seen_names.add(normalized_name)

            multiplier = 1.0
            if multiplier_index is not None:
                raw_multiplier = (
                    row[multiplier_index] if multiplier_index < len(row) else None
                )
                if raw_multiplier is not None and str(raw_multiplier).strip():
                    multiplier = _read_number(
                        raw_multiplier, "Ramadan Demand Multiplier", row_number
                    )

            items.append(
                InventoryItem(
                    product_id=product_id,
                    product_name=product_name,
                    quantity=_read_number(
                        values["quantity"], "Quantity", row_number
                    ),
                    average_daily_demand=_read_number(
                        values["average daily demand"],
                        "Average Daily Demand",
                        row_number,
                    ),
                    as_of_date=_read_date(values["as of date"], row_number),
                    ramadan_demand_multiplier=multiplier,
                )
            )

        return items
    finally:
        workbook.close()


def find_inventory_item(
    product: str,
    path: str | Path = DEFAULT_INVENTORY_FILE,
) -> InventoryItem | None:
    """Find an inventory row by exact Product Id or Product Name."""
    if not product.strip():
        raise ValueError("product must not be empty")

    requested = _normalise(product)
    return next(
        (
            item
            for item in load_inventory(path)
            if _normalise(item.product_id) == requested
            or _normalise(item.product_name) == requested
        ),
        None,
    )