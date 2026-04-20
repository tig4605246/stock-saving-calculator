"""Tests for pkg.forecast._power.decimal_power."""

from decimal import Decimal

import pytest

from pkg.forecast._power import decimal_power


class TestDecimalPower:
    def test_integer_exponent(self) -> None:
        assert decimal_power(Decimal("2"), Decimal("3")) == Decimal("8")

    def test_zero_exponent_returns_one(self) -> None:
        assert decimal_power(Decimal("5"), Decimal("0")) == Decimal("1")

    def test_fractional_exponent_matches_math_pow_within_tolerance(self) -> None:
        # (1.07) ** (1/12) == 1.00565414538...
        result = decimal_power(Decimal("1.07"), Decimal(1) / Decimal(12))
        expected = Decimal("1.00565414538")
        assert abs(result - expected) < Decimal("1e-9")

    def test_negative_exponent(self) -> None:
        result = decimal_power(Decimal("2"), Decimal("-1"))
        assert abs(result - Decimal("0.5")) < Decimal("1e-9")

    def test_rejects_non_decimal_base(self) -> None:
        with pytest.raises(TypeError):
            decimal_power(2, Decimal("3"))  # type: ignore[arg-type]

    def test_rejects_non_decimal_exponent(self) -> None:
        with pytest.raises(TypeError):
            decimal_power(Decimal("2"), 3)  # type: ignore[arg-type]

    def test_rejects_non_positive_base_for_fractional_exp(self) -> None:
        with pytest.raises(ValueError, match="positive base"):
            decimal_power(Decimal("0"), Decimal("0.5"))
        with pytest.raises(ValueError, match="positive base"):
            decimal_power(Decimal("-1"), Decimal("0.5"))
