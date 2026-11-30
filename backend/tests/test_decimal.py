from decimal import Decimal, InvalidOperation

import pytest

from src.utils.decimal import optional_round_to_two_decimals, round_to_two_decimals


@pytest.mark.parametrize(
    ("value", "expected"),
    [
        ("4", "4.00"),
        ("2.4", "2.40"),
        ("4.055", "4.06"),
        ("10.999", "11.00"),
        ("-1.005", "-1.01"),
        (0.1 + 0.2, "0.30"),
    ],
)
def test_round_to_two_decimals(value, expected):
    assert round_to_two_decimals(value) == Decimal(expected)


def test_optional_round_preserves_none():
    assert optional_round_to_two_decimals(None) is None
    assert optional_round_to_two_decimals("2.4") == Decimal("2.40")


@pytest.mark.parametrize(
    ("value", "expected"),
    [
        (Decimal("1E+2"), "100.00"),
        (5, "5.00"),
        (" 2.4 ", "2.40"),
        ("0.005", "0.01"),
        ("-0.005", "-0.01"),
        ("0.004", "0.00"),
        (1e-7, "0.00"),
        ("999999999999.999", "1000000000000.00"),
    ],
)
def test_round_to_two_decimals_bordes(value, expected):
    assert round_to_two_decimals(value) == Decimal(expected)


def test_redondeo_es_half_up_no_banker():
    """5 exacto sube siempre; no se usa el redondeo bancario de Python."""
    assert round_to_two_decimals("2.125") == Decimal("2.13")
    assert round_to_two_decimals("2.135") == Decimal("2.14")


@pytest.mark.parametrize(
    ("value", "error"),
    [
        (float("nan"), ValueError),
        (float("inf"), ValueError),
        (True, (InvalidOperation, ValueError)),
    ],
)
def test_valores_no_numericos_fallan(value, error):
    with pytest.raises(error):
        round_to_two_decimals(value)
