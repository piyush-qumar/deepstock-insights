import numpy as np
import pytest

from ml.features import FEATURES, build_features, label, _growth
from ml.parsing import Company, load_company, parse_number, parse_period


@pytest.mark.parametrize("raw,expected", [("1,234", 1234.0), ("24%", 24.0), ("-11.40", -11.4)])
def test_parse_number(raw, expected):
    assert parse_number(raw) == expected


@pytest.mark.parametrize("raw", ["", "-", None, "abc"])
def test_parse_number_missing(raw):
    assert np.isnan(parse_number(raw))


def test_parse_period():
    assert parse_period("Mar 2024") == (2024, 3)
    assert parse_period("TTM") is None
    assert parse_period("Mar 20169m") is None


def test_growth_handles_negative_base():
    # A loss shrinking from -100 to -50 is an improvement, not a decline.
    assert _growth(-50, -100) == pytest.approx(0.5)
    assert _growth(50, 100) == pytest.approx(-0.5)
    assert np.isnan(_growth(10, 0))


def make_company(profits: dict[int, float], sales: dict[int, float]) -> Company:
    return Company("TEST", annual={"Profit & Loss": {"Net Profit": profits, "Sales": sales}})


def test_label():
    c = make_company({2023: 10, 2024: 12}, {2023: 100, 2024: 110})
    assert label(c, 2023) == 1.0
    assert np.isnan(label(c, 2024))  # future unknown


def test_features_are_point_in_time():
    """Changing next year's numbers must not change this year's features."""
    a = make_company({2022: 8, 2023: 10, 2024: 12}, {2022: 90, 2023: 100, 2024: 110})
    b = make_company({2022: 8, 2023: 10, 2024: -999}, {2022: 90, 2023: 100, 2024: 1})
    fa, fb = build_features(a, 2023), build_features(b, 2023)
    assert set(fa) == set(FEATURES)
    for k in FEATURES:
        assert (np.isnan(fa[k]) and np.isnan(fb[k])) or fa[k] == fb[k], k


def test_real_csv_parses(tmp_path):
    csv = tmp_path / "ABC.csv"
    csv.write_text(
        "Section,,Mar 2023,Jun 2023,Mar 2024,TTM\n"
        "Quarterly Results,Sales,10,11,12,\n"
        "Profit & Loss,Sales,40,,48,50\n"
        "Profit & Loss,Net Profit,4,,6,7\n"
        "Profit & Loss,OPM %,10%,,12%,\n"
        ",,,,,\n"
    )
    c = load_company(csv)
    assert c.a("Profit & Loss", "Sales", year=2024) == 48
    assert c.q("Quarterly Results", "Sales", period=(2023, 6)) == 11
    assert c.fiscal_years == [2023, 2024]
    assert build_features(c, 2024)["profit_growth_1y"] == pytest.approx(0.5)
