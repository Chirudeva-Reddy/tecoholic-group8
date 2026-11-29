from dataclasses import dataclass
from pathlib import Path

from openpyxl import load_workbook


REPOSITORY_ROOT = Path(__file__).resolve().parents[3]
DEFAULT_SUPPLIER_FILE = REPOSITORY_ROOT / "data" / "synthetic" / "suppliers.xlsx"

REQUIRED_HEADERS = (
    "supplier name",
    "address",
    "phone no.",
    "email",
    "products",
)


@dataclass(frozen=True)
class Supplier:
    name: str
    address: str
    phone: str
    email: str
    products: tuple[str, ...]


def _normalise(value: str) -> str:
    return " ".join(value.casefold().split())


def load_suppliers(
    path: str | Path = DEFAULT_SUPPLIER_FILE,
) -> list[Supplier]:
    """Load and validate suppliers from the Suppliers worksheet."""
    source = Path(path)
    if not source.is_file():
        raise FileNotFoundError(f"Supplier workbook not found: {source}")

    workbook = load_workbook(source, read_only=True, data_only=True)
    try:
        sheet_name = next(
            (
                name
                for name in workbook.sheetnames
                if _normalise(name) == "suppliers"
            ),
            None,
        )
        if sheet_name is None:
            raise ValueError("Workbook must contain a 'Suppliers' worksheet")

        worksheet = workbook[sheet_name]
        header_row = next(
            worksheet.iter_rows(min_row=1, max_row=1, values_only=True),
            (),
        )
        headers = [
            _normalise(str(value)) if value is not None else ""
            for value in header_row
        ]

        if len(headers) != len(set(headers)):
            raise ValueError("Supplier worksheet contains duplicate headers")

        missing_headers = [
            header for header in REQUIRED_HEADERS if header not in headers
        ]
        if missing_headers:
            raise ValueError(
                "Supplier worksheet is missing required headers: "
                + ", ".join(missing_headers)
            )

        column_indexes = {
            header: headers.index(header) for header in REQUIRED_HEADERS
        }
        suppliers: list[Supplier] = []

        for row_number, row in enumerate(
            worksheet.iter_rows(min_row=2, values_only=True),
            start=2,
        ):
            values = {
                header: row[index] if index < len(row) else None
                for header, index in column_indexes.items()
            }

            if all(value is None or str(value).strip() == "" for value in values.values()):
                continue

            missing_values = [
                header
                for header, value in values.items()
                if value is None or str(value).strip() == ""
            ]
            if missing_values:
                raise ValueError(
                    f"Supplier worksheet row {row_number} has empty fields: "
                    + ", ".join(missing_values)
                )

            products = tuple(
                product.strip()
                for product in str(values["products"]).replace(",", ";").split(";")
                if product.strip()
            )
            if not products:
                raise ValueError(
                    f"Supplier worksheet row {row_number} has no products"
                )

            suppliers.append(
                Supplier(
                    name=str(values["supplier name"]).strip(),
                    address=str(values["address"]).strip(),
                    phone=str(values["phone no."]).strip(),
                    email=str(values["email"]).strip(),
                    products=products,
                )
            )

        return suppliers
    finally:
        workbook.close()


def find_suppliers_for_product(
    product: str,
    path: str | Path = DEFAULT_SUPPLIER_FILE,
) -> list[Supplier]:
    """Return suppliers whose product list matches the requested product."""
    requested_product = _normalise(product)
    if not requested_product:
        raise ValueError("product must not be empty")

    return [
        supplier
        for supplier in load_suppliers(path)
        if any(
            _normalise(listed_product) == requested_product
            for listed_product in supplier.products
        )
    ]