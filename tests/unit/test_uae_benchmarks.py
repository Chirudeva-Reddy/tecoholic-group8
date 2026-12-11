import pytest

from supplychain_copilot.tools.uae_benchmarks import (
    LPI_HEADERS,
    PORT_HEADERS,
    TRADE_HEADERS,
    calculate_tariff_sensitivity,
    clearance_benchmark,
    compare_port_alternatives,
    compare_uae_lpi,
    load_lpi_scores,
    load_port_alternatives,
    load_trade_indicators,
    uae_container_throughput,
)


def _write(path, headers, rows):
    path.write_text(
        "\n".join([",".join(headers), *(",".join(map(str, row)) for row in rows)]) + "\n",
        encoding="utf-8",
    )
    return path


LPI_ROWS = [
    ("ARE", "United Arab Emirates", 2018, 3.9, 3.6, 4.0, 3.8, 3.9, 3.9, 4.3),
    ("ARE", "United Arab Emirates", 2022, 4.0, 3.7, 4.1, 3.8, 4.0, 4.1, 4.2),
    ("BHR", "Bahrain", 2022, 3.3, 3.0, 3.3, 3.2, 3.3, 3.3, 3.4),
    ("KWT", "Kuwait", 2022, 3.2, 3.2, 3.6, 3.2, 2.9, 3.3, 2.8),
    ("OMN", "Oman", 2022, 3.3, 3.0, 3.2, 3.4, 3.2, 3.9, 3.1),
    ("QAT", "Qatar", 2022, 3.5, 3.1, 3.8, 3.1, 3.9, 3.6, 3.5),
    ("SAU", "Saudi Arabia", 2022, 3.4, 3.0, 3.6, 3.3, 3.3, 3.5, 3.6),
    ("SGP", "Singapore", 2022, 4.3, 4.2, 4.6, 4.0, 4.4, 4.4, 4.3),
]

TRADE_ROWS = [
    ("ARE", "United Arab Emirates", 2020, "IS.SHP.GOOD.TU", "Container port traffic", 18000000, "TEU"),
    ("ARE", "United Arab Emirates", 2021, "IS.SHP.GOOD.TU", "Container port traffic", 20000000, "TEU"),
    ("ARE", "United Arab Emirates", 2021, "TM.TAX.MRCH.SM.AR.ZS", "Tariff simple mean", 4.0, "percent"),
    ("ARE", "United Arab Emirates", 2021, "TM.TAX.MRCH.WM.AR.ZS", "Tariff weighted mean", 2.5, "percent"),
    ("ARE", "United Arab Emirates", 2022, "TM.TAX.MRCH.SM.AR.ZS", "Tariff simple mean", 3.0, "percent"),
]

PORT_ROWS = [
    ("JEA", "Jebel Ali Port", "Dubai", "sea", "yes", 0, 2, 0.5, 0, 0, "Baseline", "synthetic"),
    ("KHP", "Khalifa Port", "Abu Dhabi", "sea", "yes", 0.5, 2, 1, 900, 0, "Divert", "synthetic"),
    ("KFK", "Khor Fakkan Port", "Sharjah", "sea", "no", -1, 2, 1, 1400, 0, "East coast", "synthetic"),
    ("DWC", "Sea-air via DWC", "Dubai", "sea-air", "no", -2, 1, 1, 0, 9, "Sea-air", "synthetic"),
]


@pytest.fixture
def lpi_file(tmp_path):
    return _write(tmp_path / "lpi.csv", LPI_HEADERS, LPI_ROWS)


@pytest.fixture
def trade_file(tmp_path):
    return _write(tmp_path / "trade.csv", TRADE_HEADERS, TRADE_ROWS)


@pytest.fixture
def port_file(tmp_path):
    return _write(tmp_path / "ports.csv", PORT_HEADERS, PORT_ROWS)


# Loaders: committed data -------------------------------------------------


def test_committed_public_and_synthetic_files_load():
    scores = load_lpi_scores()
    indicators = load_trade_indicators()
    ports = load_port_alternatives()

    assert {s.country_iso3 for s in scores} == {"ARE", "BHR", "KWT", "OMN", "QAT", "SAU", "SGP"}
    assert {i.indicator_code for i in indicators} >= {
        "IS.SHP.GOOD.TU",
        "TM.TAX.MRCH.SM.AR.ZS",
        "TM.TAX.MRCH.WM.AR.ZS",
    }
    assert {p.option_id for p in ports} == {"JEA", "KHP", "KFK", "FJR", "DWC"}
    assert all(p.data_classification == "synthetic" for p in ports)


def test_committed_benchmarks_produce_results():
    assert len(compare_uae_lpi()) == 7
    assert uae_container_throughput().teu > 0
    assert calculate_tariff_sensitivity(1000).duty_at_simple_mean > 0


# Loaders: schema validation ----------------------------------------------


def test_loader_rejects_wrong_headers(tmp_path):
    path = _write(tmp_path / "lpi.csv", ("country", "year"), [("ARE", 2022)])
    with pytest.raises(ValueError, match="headers"):
        load_lpi_scores(path)


def test_loader_rejects_missing_file(tmp_path):
    with pytest.raises(FileNotFoundError):
        load_trade_indicators(tmp_path / "missing.csv")


@pytest.mark.parametrize(
    ("row", "message"),
    [
        (("UAE1", "UAE", 2022, 4, 4, 4, 4, 4, 4, 4), "ISO"),
        (("ARE", "UAE", "22", 4, 4, 4, 4, 4, 4, 4), "year"),
        (("ARE", "UAE", 2022, 6.0, 4, 4, 4, 4, 4, 4), "between"),
        (("ARE", "UAE", 2022, "n/a", 4, 4, 4, 4, 4, 4), "numeric"),
        (("ARE", "UAE", 2022, "nan", 4, 4, 4, 4, 4, 4), "between"),
        (("ARE", "UAE", 2022, "", 4, 4, 4, 4, 4, 4), "empty"),
    ],
)
def test_lpi_loader_rejects_malformed_rows(tmp_path, row, message):
    path = _write(tmp_path / "lpi.csv", LPI_HEADERS, [row])
    with pytest.raises(ValueError, match=message):
        load_lpi_scores(path)


def test_lpi_loader_rejects_duplicate_country_year(tmp_path):
    path = _write(tmp_path / "lpi.csv", LPI_HEADERS, [LPI_ROWS[0], LPI_ROWS[0]])
    with pytest.raises(ValueError, match="duplicate"):
        load_lpi_scores(path)


def test_loader_rejects_short_row(tmp_path):
    path = tmp_path / "trade.csv"
    path.write_text(",".join(TRADE_HEADERS) + "\nARE,UAE,2021\n", encoding="utf-8")
    with pytest.raises(ValueError, match="number of fields"):
        load_trade_indicators(path)


def test_trade_loader_rejects_percent_above_100(tmp_path):
    row = ("ARE", "UAE", 2021, "TM.TAX.MRCH.SM.AR.ZS", "Tariff", 140, "percent")
    path = _write(tmp_path / "trade.csv", TRADE_HEADERS, [row])
    with pytest.raises(ValueError, match="between"):
        load_trade_indicators(path)


def test_port_loader_requires_synthetic_label(tmp_path):
    row = PORT_ROWS[0][:-1] + ("public",)
    path = _write(tmp_path / "ports.csv", PORT_HEADERS, [row])
    with pytest.raises(ValueError, match="synthetic"):
        load_port_alternatives(path)


def test_port_loader_requires_jebel_ali_baseline(tmp_path):
    path = _write(tmp_path / "ports.csv", PORT_HEADERS, PORT_ROWS[1:])
    with pytest.raises(ValueError, match="JEA"):
        load_port_alternatives(path)


def test_port_loader_rejects_unknown_mode(tmp_path):
    row = PORT_ROWS[0][:3] + ("rail",) + PORT_ROWS[0][4:]
    path = _write(tmp_path / "ports.csv", PORT_HEADERS, [row])
    with pytest.raises(ValueError, match="mode"):
        load_port_alternatives(path)


# LPI benchmarks ----------------------------------------------------------


def test_lpi_comparison_uses_latest_year_peer_mean_and_rank(lpi_file):
    by_component = {b.component: b for b in compare_uae_lpi(path=lpi_file)}
    customs = by_component["customs"]

    assert customs.year == 2022
    assert customs.uae_score == 3.7
    assert customs.gcc_peer_mean == pytest.approx((3.0 + 3.2 + 3.0 + 3.1 + 3.0) / 5)
    assert customs.singapore_score == 4.2
    assert customs.uae_rank == 2
    assert customs.countries_ranked == 7
    assert "Logistics Performance Index 2022" in customs.source


def test_lpi_comparison_shares_rank_on_ties(tmp_path):
    rows = [row for row in LPI_ROWS if row[2] == 2022]
    rows[-1] = ("SGP", "Singapore", 2022, 4.0, 3.7, 4.1, 3.8, 4.0, 4.1, 4.2)
    path = _write(tmp_path / "lpi.csv", LPI_HEADERS, rows)

    assert all(b.uae_rank == 1 for b in compare_uae_lpi(path=path))


def test_lpi_comparison_rejects_year_without_peers(lpi_file):
    with pytest.raises(LookupError, match="missing peers"):
        compare_uae_lpi(2018, lpi_file)


def test_lpi_comparison_rejects_unknown_year(lpi_file):
    with pytest.raises(LookupError, match="2030"):
        compare_uae_lpi(2030, lpi_file)


def test_clearance_benchmark_returns_customs_and_timeliness(lpi_file):
    customs, timeliness = clearance_benchmark(path=lpi_file)

    assert (customs.component, customs.uae_score) == ("customs", 3.7)
    assert (timeliness.component, timeliness.uae_score) == ("timeliness", 4.2)


# Container throughput ----------------------------------------------------


def test_container_throughput_reports_latest_year_and_change(trade_file):
    result = uae_container_throughput(path=trade_file)

    assert result.year == 2021
    assert result.teu == 20_000_000
    assert result.previous_year == 2020
    assert result.change_percent == pytest.approx(11.11)
    assert "not Jebel Ali alone" in result.scope


def test_container_throughput_without_prior_year(trade_file):
    result = uae_container_throughput(2020, trade_file)

    assert result.previous_year is None
    assert result.change_percent is None


def test_container_throughput_rejects_missing_year(trade_file):
    with pytest.raises(LookupError):
        uae_container_throughput(1999, trade_file)


# Tariff sensitivity ------------------------------------------------------


def test_tariff_sensitivity_uses_latest_year_with_both_means(trade_file):
    result = calculate_tariff_sensitivity(200_000, path=trade_file)

    assert result.benchmark_year == 2021  # 2022 has only a simple mean
    assert result.duty_at_simple_mean == 8_000
    assert result.duty_at_weighted_mean == 5_000
    assert result.landed_cost_at_simple_mean == 208_000
    assert result.landed_cost_at_weighted_mean == 205_000
    assert result.duty_per_percentage_point == 2_000
    assert "Dubai Customs" in result.caveat


def test_tariff_sensitivity_of_zero_value_is_zero(trade_file):
    result = calculate_tariff_sensitivity(0, path=trade_file)

    assert result.duty_at_simple_mean == result.landed_cost_at_weighted_mean == 0


@pytest.mark.parametrize("value", [-1, float("inf"), float("nan"), True])
def test_tariff_sensitivity_rejects_invalid_value(trade_file, value):
    with pytest.raises(ValueError, match="cif_value"):
        calculate_tariff_sensitivity(value, path=trade_file)


def test_tariff_sensitivity_rejects_year_without_both_means(trade_file):
    with pytest.raises(LookupError, match="2022"):
        calculate_tariff_sensitivity(1000, 2022, trade_file)


# Port and sea-air diversion ----------------------------------------------


def test_diversion_avoids_jebel_ali_delay(port_file):
    options = compare_port_alternatives(
        remaining_transit_days=4,
        jebel_ali_delay_days=5,
        teu=2,
        cargo_weight_kg=10_000,
        days_of_cover=6,
        path=port_file,
    )
    by_id = {o.option_id: o for o in options}

    # Planned: 4 transit + 5 delay + 2 dwell + 0.5 inland.
    assert by_id["JEA"].eta_days == 11.5
    assert by_id["JEA"].extra_cost_aed == 0
    assert by_id["JEA"].stockout_gap_days == 5.5
    # Khalifa: 4 + 0.5 + 2 + 1, at 900 AED per TEU.
    assert by_id["KHP"].eta_days == 7.5
    assert by_id["KHP"].days_saved_vs_planned == 4
    assert by_id["KHP"].extra_cost_aed == 1_800
    assert by_id["KHP"].stockout_gap_days == 1.5
    # Sea-air: 4 - 2 + 1 + 1, priced per kg.
    assert by_id["DWC"].eta_days == 4
    assert by_id["DWC"].extra_cost_aed == 90_000
    assert by_id["DWC"].stockout_gap_days == 0
    assert [o.option_id for o in options] == ["DWC", "KFK", "KHP", "JEA"]


def test_hormuz_closure_rules_out_ports_inside_the_strait(port_file):
    options = compare_port_alternatives(
        remaining_transit_days=4,
        jebel_ali_delay_days=0,
        teu=1,
        cargo_weight_kg=1_000,
        hormuz_closed=True,
        path=port_file,
    )

    available = [o.option_id for o in options if o.available]
    closed = [o for o in options if not o.available]
    assert available == ["DWC", "KFK"]
    assert {o.option_id for o in closed} == {"JEA", "KHP"}
    assert all(o.eta_days is None and "Hormuz" in o.unavailable_reason for o in closed)
    assert options[-2:] == closed


def test_sea_air_cost_asks_for_missing_weight(port_file):
    options = compare_port_alternatives(
        remaining_transit_days=4, jebel_ali_delay_days=0, teu=1, path=port_file
    )
    sea_air = next(o for o in options if o.option_id == "DWC")

    assert sea_air.extra_cost_aed is None
    assert sea_air.missing_inputs == ("cargo_weight_kg",)


def test_negative_transit_offset_never_arrives_before_today(port_file):
    options = compare_port_alternatives(
        remaining_transit_days=1, jebel_ali_delay_days=0, teu=1, path=port_file
    )
    sea_air = next(o for o in options if o.option_id == "DWC")

    assert sea_air.eta_days == 2  # max(0, 1 - 2) + 1 dwell + 1 transfer


def test_stockout_gap_is_omitted_without_days_of_cover(port_file):
    options = compare_port_alternatives(
        remaining_transit_days=4, jebel_ali_delay_days=2, teu=1, path=port_file
    )

    assert all(o.stockout_gap_days is None for o in options)


@pytest.mark.parametrize(
    "field",
    ["remaining_transit_days", "jebel_ali_delay_days", "teu", "cargo_weight_kg", "days_of_cover"],
)
def test_diversion_rejects_negative_inputs(port_file, field):
    arguments = {
        "remaining_transit_days": 4,
        "jebel_ali_delay_days": 1,
        "teu": 1,
        "cargo_weight_kg": 100,
        "days_of_cover": 3,
        field: -1,
    }
    with pytest.raises(ValueError, match=field):
        compare_port_alternatives(**arguments, path=port_file)
