"""Retirement drawdown and safe-withdrawal calculations."""
from __future__ import annotations

from decimal import Decimal

from pkg.finance.money import Money
from pkg.forecast.compounding import annual_to_monthly_rate

__all__ = [
    "monthly_withdraw_for_years",
    "swr_monthly",
]

_ZERO = Decimal(0)
_ONE = Decimal(1)
_TWELVE = Decimal(12)


def _require_decimal_rate(value: Decimal, name: str) -> None:
    if type(value) is not Decimal:
        raise TypeError(f"{name} must be Decimal, got {type(value).__name__}")


def monthly_withdraw_for_years(
    corpus: Money, annual_rate: Decimal, years: int
) -> Money:
    """Fixed-term retirement withdrawal (ordinary annuity).

    Formula: ``monthly = corpus * j / (1 - (1+j)**-m)`` where ``j`` is the
    effective monthly rate and ``m = years * 12``. Degenerates to ``corpus / m``
    when ``j == 0``.

    Args:
        corpus: Retirement corpus.
        annual_rate: Annual rate as Decimal fraction.
        years: Number of retirement years; must be > 0.

    Returns:
        Monthly withdrawal as Money.

    Raises:
        TypeError: If ``annual_rate`` is not a Decimal.
        ValueError: If ``years <= 0``.
    """
    _require_decimal_rate(annual_rate, "annual_rate")
    if years <= 0:
        raise ValueError("years must be > 0")
    m = years * 12
    j = annual_to_monthly_rate(annual_rate)
    if j == _ZERO:
        return Money(corpus.amount / Decimal(m), corpus.currency)
    denom = _ONE - (_ONE + j) ** (-m)
    return Money(corpus.amount * j / denom, corpus.currency)


def swr_monthly(corpus: Money, swr_rate: Decimal) -> Money:
    """Safe-withdrawal rate (SWR) monthly income.

    Args:
        corpus: Retirement corpus.
        swr_rate: Annual SWR as Decimal fraction (e.g. 0.04 for 4%).

    Returns:
        Monthly withdrawal.

    Raises:
        TypeError: If ``swr_rate`` is not a Decimal.
    """
    _require_decimal_rate(swr_rate, "swr_rate")
    return corpus * (swr_rate / _TWELVE)
