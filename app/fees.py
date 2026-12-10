"""Fee calculation for transfers.

The original version had four bugs:
  1. `amount * 0.3` charged 30%, not 3%.
  2. `fee == 2` compared instead of assigning, so the minimum was never applied.
  3. `round(fee)` rounded to whole dollars (2.25 -> 2) instead of cents.
  4. It used floats, which cannot store most cent values exactly
     (0.1 + 0.2 != 0.3). Money should use Decimal.
"""

from decimal import ROUND_HALF_UP, Decimal

FEE_RATE = Decimal("0.03")      # 3%
MINIMUM_FEE = Decimal("2.00")   # USD
CENT = Decimal("0.01")


def calculate_fee(amount) -> Decimal:
    """Return the fee for a transfer amount: 3% of the amount, minimum USD 2.00,
    rounded to the nearest cent (halves round up, as people expect with money)."""
    # Convert through str() so a float like 66.67 becomes exactly Decimal("66.67").
    amount = Decimal(str(amount))
    if amount <= 0:
        raise ValueError("amount must be greater than zero")

    fee = max(amount * FEE_RATE, MINIMUM_FEE)
    return fee.quantize(CENT, rounding=ROUND_HALF_UP)
