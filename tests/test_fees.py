from decimal import Decimal

import pytest

from app.fees import calculate_fee


@pytest.mark.parametrize(
    "amount, expected_fee",
    [
        # The five cases from the brief
        ("10.00", "2.00"),
        ("50.00", "2.00"),
        ("66.67", "2.00"),
        ("100.00", "3.00"),
        ("1000.00", "30.00"),
        # Extra cases
        ("75.00", "2.25"),  # keeps the cents
        ("75.50", "2.27"),  # 2.265 rounds half up
    ],
)
def test_calculate_fee(amount, expected_fee):
    assert calculate_fee(Decimal(amount)) == Decimal(expected_fee)