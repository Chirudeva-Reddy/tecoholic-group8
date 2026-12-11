from datetime import date

import pytest
from openpyxl import Workbook

from supplychain_copilot.tools.inventory_data import find_inventory_item, load_inventory
from supplychain_copilot.tools.suppliers import find_suppliers_for_product, load_suppliers


def _workbook(tmp_path, headers, rows, sheet_title="Inventory", extra_sheet=False):
    workbook = Workbook()
    sheet = workbook.active
    sheet.title = sheet_title
    sheet.append(headers)
    for row in rows:
        sheet.append(row)
    if extra_sheet:
        workbook.create_sheet("Data Notice").append(("Data classification", "SYNTHETIC"))
    path = tmp_path / "inventory.xlsx"
    workbook.save(path)
    return path


BASE_HEADERS = ["Product Id", "Product Name", "Quantity", "Average Daily Demand", "As of date"]


def test_committed_inventory_keeps_original_ids_and_adds_uae_skus():
    items = {item.product_id: item for item in load_inventory()}

    assert {f"PRD-{n:03d}" for n in range(1, 36)} == set(items)
    assert items["PRD-001"].product_name == "Pet Food"
    assert items["PRD-001"].quantity == 145
    assert items["PRD-026"].product_name == "Medjool Dates"
    assert items["PRD-026"].ramadan_demand_multiplier == 3.0
    assert items["PRD-026"].ramadan_daily_demand == 30


def test_committed_suppliers_cover_new_skus_from_free_zones_and_ports():
    suppliers = load_suppliers()
    assert len(suppliers) == 512

    for product in ("Medjool Dates", "Paracetamol Tablets", "Phone Chargers", "Frozen Poultry"):
        assert find_suppliers_for_product(product), product

    addresses = " ".join(s.address for s in suppliers)
    for area in ("JAFZA", "KIZAD", "Khor Fakkan", "DWC"):
        assert area in addresses


def test_every_committed_product_has_a_supplier():
    unmatched = [
        f"{item.product_id} {item.product_name}"
        for item in load_inventory()
        if not find_suppliers_for_product(item.product_name)
    ]

    assert unmatched == []


def test_ramadan_multiplier_defaults_to_one_without_column(tmp_path):
    path = _workbook(tmp_path, BASE_HEADERS, [["PRD-1", "Dates", 10, 2, "2026-11-29"]])

    item = find_inventory_item("PRD-1", path)

    assert item.ramadan_demand_multiplier == 1.0
    assert item.ramadan_daily_demand == 2
    assert item.as_of_date == date(2026, 11, 29)


def test_blank_ramadan_multiplier_defaults_to_one(tmp_path):
    headers = [*BASE_HEADERS, "Ramadan Demand Multiplier"]
    path = _workbook(tmp_path, headers, [["PRD-1", "Dates", 10, 2, "2026-11-29", None]])

    assert load_inventory(path)[0].ramadan_demand_multiplier == 1.0


def test_ramadan_multiplier_is_read_from_named_sheet_beside_notice(tmp_path):
    headers = [*BASE_HEADERS, "Ramadan Demand Multiplier", "Data Classification"]
    path = _workbook(
        tmp_path,
        headers,
        [["PRD-1", "Dates", 10, 2, "2026-11-29", 2.5, "synthetic"]],
        extra_sheet=True,
    )

    item = load_inventory(path)[0]
    assert item.ramadan_demand_multiplier == 2.5
    assert item.ramadan_daily_demand == 5


@pytest.mark.parametrize(("value", "message"), [(0, "greater than zero"), (-1, "non-negative"), ("x", "numeric")])
def test_invalid_ramadan_multiplier_is_rejected(tmp_path, value, message):
    headers = [*BASE_HEADERS, "Ramadan Demand Multiplier"]
    path = _workbook(tmp_path, headers, [["PRD-1", "Dates", 10, 2, "2026-11-29", value]])

    with pytest.raises(ValueError, match=message):
        load_inventory(path)
