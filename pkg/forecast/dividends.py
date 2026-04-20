"""Dividend-income calculations."""
from __future__ import annotations

from decimal import Decimal

from pkg.finance.money import Money

__all__ = [
    "monthly_dividend_income",
    "required_principal_for_dividend",
]

_TWELVE = Decimal(12)


def _require_decimal_rate(value: Decimal, name: str) -> None:
    if type(value) is not Decimal:
        raise TypeError(f"{name} must be Decimal, got {type(value).__name__}")


def monthly_dividend_income(principal: Money, annual_yield: Decimal) -> Money:
    """Estimate monthly dividend income from a principal and an annual yield.

    Args:
        principal: Invested principal.
        annual_yield: Annual yield as Decimal fraction (0.04 for 4%).

    Returns:
        Monthly income as Money.

    Raises:
        TypeError: If ``annual_yield`` is not a Decimal.
    """
    _require_decimal_rate(annual_yield, "annual_yield")
    return principal * (annual_yield / _TWELVE)


def required_principal_for_dividend(
    target_monthly: Money, annual_yield: Decimal
) -> Money:
    """Principal required to generate ``target_monthly`` from ``annual_yield``.

    Args:
        target_monthly: Desired monthly dividend income.
        annual_yield: Annual yield as Decimal fraction; must be > 0.

    Returns:
        Required principal as Money.

    Raises:
        TypeError: If ``annual_yield`` is not a Decimal.
        ValueError: If ``annual_yield <= 0``.
    """
    _require_decimal_rate(annual_yield, "annual_yield")
    if annual_yield <= Decimal(0):
        raise ValueError("annual_yield must be > 0")
    annual_target = target_monthly.amount * _TWELVE
    return Money(annual_target / annual_yield, target_monthly.currency)
