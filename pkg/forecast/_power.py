"""Decimal power helper — supports fractional exponents via ln/exp."""

from __future__ import annotations

from decimal import Decimal

__all__ = ["decimal_power"]


def decimal_power(base: Decimal, exponent: Decimal) -> Decimal:
    """Compute ``base ** exponent`` in pure Decimal arithmetic.

    For non-integer exponents, uses the identity ``base**exp = exp(exp * ln(base))``,
    which Python's :mod:`decimal` supports at the configured context precision
    (default 28 digits).

    Args:
        base: The base; must be positive when ``exponent`` is non-integer.
        exponent: The exponent.

    Returns:
        Decimal result.

    Raises:
        TypeError: If either argument is not Decimal.
        ValueError: If base is non-positive and exponent is non-integer.
    """
    if type(base) is not Decimal:
        raise TypeError(f"base must be Decimal, got {type(base).__name__}")
    if type(exponent) is not Decimal:
        raise TypeError(f"exponent must be Decimal, got {type(exponent).__name__}")

    if exponent == exponent.to_integral_value():
        return base ** int(exponent)

    if base <= 0:
        raise ValueError("positive base required for non-integer exponent")

    return (exponent * base.ln()).exp()
