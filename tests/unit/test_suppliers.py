import pytest
from openpyxl import Workbook

from supplychain_copilot.tools.suppliers import (
    find_suppliers_for_product,
    load_suppliers,
)


HEADERS = ["Supplier Name", "Address", "Phone No.", "Email", "Products"]


def create_workbook(path, headers=HEADERS, rows=None):
    workbook = Workbook()
    worksheet = workbook.active
    worksheet.title = "Suppliers"
    worksheet.append(headers)

    for row in rows or []:
        worksheet.append(row)

    workbook.save(path)


def test_loads_supplier_and_splits_semicolon_separated_products(tmp_path):
    workbook_path = tmp_path / "suppliers.xlsx"
    create_workbook(
        workbook_path,
        rows=[
            [
                "Demo Supplier Alpha",
                "Fictional Dubai address",
                "SYNTHETIC-NOT-A-REAL-NUMBER",
                "demo-alpha@example.invalid",
                "Medium packaging box; Stretch film",
            ]
        ],
    )

    suppliers = load_suppliers(workbook_path)

    assert len(suppliers) == 1
    assert suppliers[0].name == "Demo Supplier Alpha"
    assert suppliers[0].products == ("Medium packaging box", "Stretch film")


def test_product_lookup_ignores_case_and_extra_whitespace(tmp_path):
    workbook_path = tmp_path / "suppliers.xlsx"
    create_workbook(
        workbook_path,
        rows=[
            [
                "Demo Supplier Alpha",
                "Fictional Dubai address",
                "SYNTHETIC-NOT-A-REAL-NUMBER",
                "demo-alpha@example.invalid",
                "Medium packaging box; Stretch film",
            ]
        ],
    )

    matches = find_suppliers_for_product("  MEDIUM   PACKAGING BOX ", workbook_path)

    assert [supplier.name for supplier in matches] == ["Demo Supplier Alpha"]


def test_product_lookup_returns_empty_list_when_no_match(tmp_path):
    workbook_path = tmp_path / "suppliers.xlsx"
    create_workbook(
        workbook_path,
        rows=[
            [
                "Demo Supplier Alpha",
                "Fictional Dubai address",
                "SYNTHETIC-NOT-A-REAL-NUMBER",
                "demo-alpha@example.invalid",
                "Stretch film",
            ]
        ],
    )

    assert find_suppliers_for_product("Medium packaging box", workbook_path) == []


def test_rejects_workbook_with_missing_required_header(tmp_path):
    workbook_path = tmp_path / "suppliers.xlsx"
    create_workbook(workbook_path, headers=HEADERS[:-1])

    with pytest.raises(ValueError, match="missing required headers"):
        load_suppliers(workbook_path)


def test_rejects_row_with_missing_contact_field(tmp_path):
    workbook_path = tmp_path / "suppliers.xlsx"
    create_workbook(
        workbook_path,
        rows=[
            [
                "Demo Supplier Alpha",
                "Fictional Dubai address",
                "SYNTHETIC-NOT-A-REAL-NUMBER",
                None,
                "Medium packaging box",
            ]
        ],
    )

    with pytest.raises(ValueError, match="row 2 has empty fields"):
        load_suppliers(workbook_path)

def test_comma_separated_products_are_individually_searchable(tmp_path):
    workbook_path = tmp_path / "suppliers.xlsx"
    create_workbook(
        workbook_path,
        rows=[
            [
                "Demo Supplier Alpha",
                "Fictional Dubai address",
                "SYNTHETIC-NOT-A-REAL-NUMBER",
                "demo-alpha@example.invalid",
                "Pet Food, Cat Litter, Pet Treats, Pet Care Supplies",
            ]
        ],
    )

    matches = find_suppliers_for_product("Cat Litter", workbook_path)

    assert [supplier.name for supplier in matches] == ["Demo Supplier Alpha"]