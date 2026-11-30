from decimal import Decimal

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
