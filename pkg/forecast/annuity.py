"""Annuity and growth-simulation functions."""
from __future__ import annotations

from decimal import Decimal

from pkg.finance.money import Money

__all__ = ["fv_annuity"]

_ZERO = Decimal(0)
_ONE = Decimal(1)


def fv_annuity(
    pmt: Money,
    monthly_rate: Decimal,
    months: int,
    *,
    due: bool = False,
) -> Money:
    """Future value of a level-payment annuity, monthly compounding.

    Formula: ``FV = pmt * ((1+i)**n - 1)/i``; if ``due`` is True, multiply by ``(1+i)``.
    When ``i == 0``, degenerate to ``pmt * n``.

    Args:
        pmt: Level monthly contribution.
        monthly_rate: Effective monthly rate as a Decimal fraction.
        months: Number of compounding periods; must be >= 0.
        due: If True, annuity-due (deposit at period start); default ordinary (end).

    Returns:
        Future value as Money (same currency as ``pmt``).

    Raises:
        ValueError: If ``months < 0``.
    """
    if months < 0:
        raise ValueError("months must be >= 0")
    if months == 0:
        return Money(_ZERO, pmt.currency)
    i = monthly_rate
    n = months
    if i == _ZERO:
        return pmt * Decimal(n)
    factor = ((_ONE + i) ** n - _ONE) / i
    if due:
        factor *= _ONE + i
    return pmt * factor
