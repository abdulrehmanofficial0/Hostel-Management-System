from decimal import Decimal, ROUND_HALF_UP


TWO_PLACES = Decimal("0.01")
ZERO = Decimal("0.00")


def to_decimal(value: Decimal | int | float | str | None) -> Decimal:
    """Convert numeric input to quantized 2-decimal Decimal without float drift."""
    if value is None:
        return ZERO
    if isinstance(value, Decimal):
        return value.quantize(TWO_PLACES, rounding=ROUND_HALF_UP)
    return Decimal(str(value)).quantize(TWO_PLACES, rounding=ROUND_HALF_UP)


def round_money(amount: Decimal) -> Decimal:
    """Round Decimal monetary value to 2 decimal places (HALF_UP)."""
    return amount.quantize(TWO_PLACES, rounding=ROUND_HALF_UP)


def percent_of(amount: Decimal, rate_percent: Decimal) -> Decimal:
    """Calculate percentage of a monetary amount using Decimal math."""
    if rate_percent <= ZERO or amount <= ZERO:
        return ZERO
    return round_money((amount * rate_percent) / Decimal("100"))
