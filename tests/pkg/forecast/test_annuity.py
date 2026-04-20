"""Tests for pkg.forecast.annuity."""
from decimal import Decimal

import pytest

from pkg.finance.money import Money
from pkg.forecast.annuity import fv_annuity


TWD = "TWD"


class TestFvAnnuity:
    def test_zero_months_returns_zero(self) -> None:
        assert fv_annuity(
            pmt=Money(Decimal("100"), TWD),
            monthly_rate=Decimal("0.005"),
            months=0,
        ) == Money(Decimal("0"), TWD)

    def test_zero_rate_is_linear_sum(self) -> None:
        assert fv_annuity(
            pmt=Money(Decimal("100"), TWD),
            monthly_rate=Decimal("0"),
            months=12,
        ) == Money(Decimal("1200"), TWD)

    def test_ordinary_annuity_known_value(self) -> None:
        # Legacy float: 100 * ((1.005**12 - 1)/0.005) = 1233.5562...
        result = fv_annuity(
            pmt=Money(Decimal("100"), TWD),
            monthly_rate=Decimal("0.005"),
            months=12,
        )
        assert abs(result.amount - Decimal("1233.5562")) < Decimal("0.001")

    def test_annuity_due_multiplies_by_one_plus_rate(self) -> None:
        ordinary = fv_annuity(
            pmt=Money(Decimal("100"), TWD),
            monthly_rate=Decimal("0.005"),
            months=12,
            due=False,
        )
        due = fv_annuity(
            pmt=Money(Decimal("100"), TWD),
            monthly_rate=Decimal("0.005"),
            months=12,
            due=True,
        )
        expected = ordinary.amount * Decimal("1.005")
        assert abs(due.amount - expected) < Decimal("0.001")

    def test_negative_months_raises(self) -> None:
        with pytest.raises(ValueError, match="months must be >= 0"):
            fv_annuity(
                pmt=Money(Decimal("100"), TWD),
                monthly_rate=Decimal("0.005"),
                months=-1,
            )

    def test_due_is_keyword_only(self) -> None:
        # Passing `due` positionally must raise TypeError (keyword-only).
        with pytest.raises(TypeError):
            fv_annuity(Money(Decimal("100"), TWD), Decimal("0.005"), 12, True)  # type: ignore[misc]
