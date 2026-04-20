"""Tests for pkg.forecast.retirement."""
from decimal import Decimal

import pytest

from pkg.finance.money import Money
from pkg.forecast.retirement import monthly_withdraw_for_years, swr_monthly


TWD = "TWD"


class TestMonthlyWithdrawForYears:
    def test_known_value(self) -> None:
        # corpus=1M, 4% annual, 30 years -> ~4732.97 monthly
        result = monthly_withdraw_for_years(
            corpus=Money(Decimal("1000000"), TWD),
            annual_rate=Decimal("0.04"),
            years=30,
        )
        # Allow some tolerance for Decimal ln/exp vs float
        assert abs(result.amount - Decimal("4732.97")) < Decimal("0.05")

    def test_zero_rate_equals_corpus_over_months(self) -> None:
        # corpus / months (10 years = 120 months)
        result = monthly_withdraw_for_years(
            corpus=Money(Decimal("120000"), TWD),
            annual_rate=Decimal("0"),
            years=10,
        )
        assert result == Money(Decimal("1000"), TWD)

    def test_zero_years_raises(self) -> None:
        with pytest.raises(ValueError, match="years must be > 0"):
            monthly_withdraw_for_years(
                corpus=Money(Decimal("1000000"), TWD),
                annual_rate=Decimal("0.04"),
                years=0,
            )

    def test_negative_years_raises(self) -> None:
        with pytest.raises(ValueError, match="years must be > 0"):
            monthly_withdraw_for_years(
                corpus=Money(Decimal("1000000"), TWD),
                annual_rate=Decimal("0.04"),
                years=-5,
            )


class TestSwrMonthly:
    def test_four_percent_swr(self) -> None:
        # 1M * 4% / 12 = 3333.33
        result = swr_monthly(
            corpus=Money(Decimal("1000000"), TWD),
            swr_rate=Decimal("0.04"),
        )
        assert result == Money(Decimal("3333.3333"), TWD)

    def test_zero_swr_gives_zero(self) -> None:
        assert swr_monthly(
            corpus=Money(Decimal("1000000"), TWD),
            swr_rate=Decimal("0"),
        ) == Money(Decimal("0"), TWD)

    def test_rejects_float_swr(self) -> None:
        with pytest.raises(TypeError):
            swr_monthly(
                corpus=Money(Decimal("1000000"), TWD),
                swr_rate=0.04,  # type: ignore[arg-type]
            )
