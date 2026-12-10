from decimal import Decimal

import pytest

from app.fees import calculate_fee


# The five cases from the brief.
@pytest.mark.parametrize(
    "amount, expected",
    [
        ("10.00", "2.00"),
        ("50.00", "2.00"),
        ("66.67", "2.00"),
        ("100.00", "3.00"),
        ("1000.00", "30.00"),
    ],
)
def test_brief_examples(amount, expected):
    assert calculate_fee(Decimal(amount)) == Decimal(expected)


# Extra cases around the edges.
@pytest.mark.parametrize(
    "amount, expected",
    [
        ("66.66", "2.00"),    # 3% = 1.9998 -> minimum fee applies
        ("66.68", "2.00"),    # 3% = 2.0004 -> rounds to 2.00
        ("66.84", "2.01"),    # 3% = 2.0052 -> first amount above the minimum
        ("75.00", "2.25"),    # cents are kept (the old code returned 2)
        ("123.45", "3.70"),   # 3.7035 -> rounds down
        ("150.50", "4.52"),   # 4.515 -> half rounds UP (Python's round() gives 4.51)
    ],
)
def test_edge_cases(amount, expected):
    assert calculate_fee(Decimal(amount)) == Decimal(expected)


def test_accepts_float_and_int_without_float_errors():
    assert calculate_fee(66.67) == Decimal("2.00")
    assert calculate_fee(100) == Decimal("3.00")


def test_result_always_has_two_decimal_places():
    assert str(calculate_fee(Decimal("100"))) == "3.00"


@pytest.mark.parametrize("amount", ["0", "-5"])
def test_rejects_zero_and_negative_amounts(amount):
    with pytest.raises(ValueError):
        calculate_fee(Decimal(amount))
