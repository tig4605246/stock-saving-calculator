"""Annuity and growth-simulation functions."""

from __future__ import annotations

from decimal import Decimal

from pkg.finance.money import Money

__all__ = [
    "fv_annuity",
    "fv_with_principal",
    "simulate_growth",
    "solve_pmt_for_target_fv",
]

_ZERO = Decimal(0)
_ONE = Decimal(1)


def _require_decimal_rate(value: Decimal, name: str) -> None:
    if type(value) is not Decimal:
        raise TypeError(f"{name} must be Decimal, got {type(value).__name__}")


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
        TypeError: If ``monthly_rate`` is not a Decimal.
        ValueError: If ``months < 0``.
    """
    _require_decimal_rate(monthly_rate, "monthly_rate")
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
        TypeError: If ``monthly_rate`` is not a Decimal.
        ValueError: If currencies mismatch or ``months < 0``.
    """
    _require_decimal_rate(monthly_rate, "monthly_rate")
    if pv.currency != pmt.currency:
        raise ValueError(f"currency mismatch: {pv.currency} vs {pmt.currency}")
    if months < 0:
        raise ValueError("months must be >= 0")
    if months == 0:
        return pv
    growth = pv * ((_ONE + monthly_rate) ** months)
    return growth + fv_annuity(pmt, monthly_rate, months, due=due)


_FACTOR_FLOOR = Decimal("1e-12")


def solve_pmt_for_target_fv(
    fv_target: Money,
    pv: Money,
    monthly_rate: Decimal,
    months: int,
    *,
    due: bool = False,
) -> Money:
    """Solve for the level monthly contribution that reaches ``fv_target``.

    Given starting principal ``pv`` and ``months`` periods of monthly rate
    ``monthly_rate``, returns the ``pmt`` such that
    ``fv_with_principal(pv, pmt, monthly_rate, months, due) == fv_target``.

    Args:
        fv_target: Desired future value.
        pv: Starting principal.
        monthly_rate: Effective monthly rate as Decimal fraction.
        months: Number of periods; must be > 0.
        due: If True, deposits at period start.

    Returns:
        Required monthly PMT as Money (same currency).

    Raises:
        TypeError: If ``monthly_rate`` is not a Decimal.
        ValueError: On currency mismatch, ``months <= 0``, or degenerate factor.
    """
    _require_decimal_rate(monthly_rate, "monthly_rate")
    if fv_target.currency != pv.currency:
        raise ValueError(f"currency mismatch: {fv_target.currency} vs {pv.currency}")
    if months <= 0:
        raise ValueError("months must be > 0")
    i = monthly_rate
    n = months
    if i == _ZERO:
        factor = Decimal(n)
    else:
        factor = ((_ONE + i) ** n - _ONE) / i
        if due:
            factor *= _ONE + i
    if abs(factor) < _FACTOR_FLOOR:
        raise ValueError("factor too small to solve for pmt")
    numerator = fv_target.amount - pv.amount * ((_ONE + i) ** n)
    return Money(numerator / factor, fv_target.currency)


def simulate_growth(
    pv: Money,
    pmt: Money,
    monthly_rate: Decimal,
    months: int,
    *,
    due: bool = False,
) -> list[Money]:
    """Simulate monthly balance path for a compounding annuity with principal.

    Returns a list of length ``months + 1`` where element ``k`` is the balance
    at the end of month ``k`` (element 0 is ``pv``).

    Args:
        pv: Starting principal.
        pmt: Monthly contribution (same currency as ``pv``).
        monthly_rate: Effective monthly rate as Decimal fraction.
        months: Number of simulation steps; must be >= 0.
        due: If True, contribution is added at the start of each month (grows that month).

    Returns:
        List of Money balances, length ``months + 1``.

    Raises:
        TypeError: If ``monthly_rate`` is not a Decimal.
        ValueError: On currency mismatch or ``months < 0``.
    """
    _require_decimal_rate(monthly_rate, "monthly_rate")
    if pv.currency != pmt.currency:
        raise ValueError(f"currency mismatch: {pv.currency} vs {pmt.currency}")
    if months < 0:
        raise ValueError("months must be >= 0")
    currency = pv.currency
    balance_raw = pv.amount
    pmt_raw = pmt.amount
    rate = monthly_rate
    balances: list[Money] = [pv]
    for _ in range(months):
        if due:
            balance_raw = (balance_raw + pmt_raw) * (_ONE + rate)
        else:
            balance_raw = balance_raw * (_ONE + rate) + pmt_raw
        balances.append(Money(balance_raw, currency))
    return balances
