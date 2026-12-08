from decimal import Decimal, ROUND_HALF_UP

FEE_RATE = Decimal("0.03")
MIN_FEE = Decimal("2.00")


def calculate_fee(amount: Decimal) -> Decimal:
    """Return the fee in USD: 3% of the amount, with a minimum of 2.00."""
    fee = (amount * FEE_RATE).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    return max(fee, MIN_FEE)