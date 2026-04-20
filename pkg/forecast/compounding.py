"""Compounding rate conversions."""
from __future__ import annotations

from decimal import Decimal

from pkg.forecast._power import decimal_power

__all__ = ["annual_to_monthly_rate"]

_ONE = Decimal(1)
_TWELVE = Decimal(12)


def annual_to_monthly_rate(annual_rate: Decimal) -> Decimal:
    """Convert an annual CAGR (as a fractional Decimal) to an effective monthly rate.

    Formula: ``i_m = (1 + r_a) ** (1/12) - 1``.

    Args:
        annual_rate: Annual rate as a Decimal fraction (0.07 for 7%).

    Returns:
        The effective monthly rate as a Decimal.

    Raises:
        TypeError: If ``annual_rate`` is not a Decimal.
        ValueError: If ``annual_rate <= -1`` (ln(0) or ln of negative is undefined).
    """
    if type(annual_rate) is not Decimal:
        raise TypeError(
            f"annual_rate must be Decimal, got {type(annual_rate).__name__}"
        )
    if annual_rate <= Decimal("-1"):
        raise ValueError("annual_rate must be > -1")
    return decimal_power(_ONE + annual_rate, _ONE / _TWELVE) - _ONE
