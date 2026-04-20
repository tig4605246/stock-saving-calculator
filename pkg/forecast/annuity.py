"""Annuity and growth-simulation functions."""
from __future__ import annotations

from decimal import Decimal

from pkg.finance.money import Money

__all__ = ["fv_annuity", "fv_with_principal"]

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


def fv_with_principal(
    pv: Money,
    pmt: Money,
    monthly_rate: Decimal,
    months: int,
    *,
    due: bool = False,
) -> Money:
    """Future value of an initial principal plus a level annuity.

    Formula: ``FV = pv*(1+i)**n + fv_annuity(pmt, i, n, due)``.

    Args:
        pv: Initial principal.
        pmt: Level monthly contribution (same currency as ``pv``).
        monthly_rate: Effective monthly rate as a Decimal fraction.
        months: Number of compounding periods; must be >= 0.
        due: If True, contributions at period start.

    Returns:
        Future value as Money (currency matches ``pv``).

    Raises:
        ValueError: If currencies mismatch or ``months < 0``.
    """
    if pv.currency != pmt.currency:
        raise ValueError(
            f"currency mismatch: {pv.currency} vs {pmt.currency}"
        )
    if months < 0:
        raise ValueError("months must be >= 0")
    if months == 0:
        return pv
    growth = pv * ((_ONE + monthly_rate) ** months)
    return growth + fv_annuity(pmt, monthly_rate, months, due=due)
