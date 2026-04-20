"""Tests for pkg.forecast.dividends."""

from decimal import Decimal

import pytest

from pkg.finance.money import Money
from pkg.forecast.dividends import (
    monthly_dividend_income,
    required_principal_for_dividend,
)

TWD = "TWD"


class TestMonthlyDividendIncome:
    def test_known_value(self) -> None:
        # 1,000,000 * 4% / 12 = 3333.3333...
        result = monthly_dividend_income(
            principal=Money(Decimal("1000000"), TWD),
            annual_yield=Decimal("0.04"),
        )
        assert result == Money(Decimal("3333.3333"), TWD)

    def test_zero_yield_gives_zero(self) -> None:
        assert monthly_dividend_income(
            principal=Money(Decimal("1000000"), TWD),
            annual_yield=Decimal("0"),
        ) == Money(Decimal("0"), TWD)

    def test_rejects_float_yield(self) -> None:
        with pytest.raises(TypeError):
            monthly_dividend_income(
                principal=Money(Decimal("1000000"), TWD),
                annual_yield=0.04,  # type: ignore[arg-type]
            )


class TestRequiredPrincipalForDividend:
    def test_known_value(self) -> None:
        # 5000 * 12 / 0.04 = 1,500,000
        result = required_principal_for_dividend(
            target_monthly=Money(Decimal("5000"), TWD),
            annual_yield=Decimal("0.04"),
        )
        assert result == Money(Decimal("1500000"), TWD)

    def test_zero_yield_raises(self) -> None:
        with pytest.raises(ValueError, match="annual_yield must be > 0"):
            required_principal_for_dividend(
                target_monthly=Money(Decimal("5000"), TWD),
                annual_yield=Decimal("0"),
            )

    def test_negative_yield_raises(self) -> None:
        with pytest.raises(ValueError, match="annual_yield must be > 0"):
            required_principal_for_dividend(
                target_monthly=Money(Decimal("5000"), TWD),
                annual_yield=Decimal("-0.01"),
            )

    def test_rejects_float_yield(self) -> None:
        with pytest.raises(TypeError):
            required_principal_for_dividend(
                target_monthly=Money(Decimal("5000"), TWD),
                annual_yield=0.04,  # type: ignore[arg-type]
            )
