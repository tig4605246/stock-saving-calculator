"""Tests for pkg.forecast.retirement."""

from decimal import Decimal
from itertools import pairwise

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


from pkg.forecast.retirement import simulate_drawdown  # noqa: E402


class TestSimulateDrawdown:
    def test_zero_months_returns_corpus_only(self) -> None:
        corpus = Money(Decimal("1000000"), TWD)
        assert simulate_drawdown(
            corpus=corpus,
            monthly_withdraw=Money(Decimal("4000"), TWD),
            annual_rate=Decimal("0.04"),
            months=0,
        ) == [corpus]

    def test_length_matches_months_plus_one_when_not_depleted(self) -> None:
        paths = simulate_drawdown(
            corpus=Money(Decimal("1000000"), TWD),
            monthly_withdraw=Money(Decimal("1000"), TWD),
            annual_rate=Decimal("0.04"),
            months=24,
        )
        assert len(paths) == 25

    def test_stops_at_depletion(self) -> None:
        # Corpus depletes quickly under heavy withdraw & zero return
        paths = simulate_drawdown(
            corpus=Money(Decimal("10000"), TWD),
            monthly_withdraw=Money(Decimal("2000"), TWD),
            annual_rate=Decimal("0"),
            months=100,
        )
        # Balance hits 0 around month 5 (10000 / 2000)
        assert paths[-1].amount == Decimal("0")
        assert len(paths) < 100  # stopped early

    def test_currency_mismatch_raises(self) -> None:
        with pytest.raises(ValueError, match="currency mismatch"):
            simulate_drawdown(
                corpus=Money(Decimal("1000000"), "TWD"),
                monthly_withdraw=Money(Decimal("1000"), "USD"),
                annual_rate=Decimal("0.04"),
                months=24,
            )

    def test_negative_months_raises(self) -> None:
        with pytest.raises(ValueError, match="months must be >= 0"):
            simulate_drawdown(
                corpus=Money(Decimal("1000000"), TWD),
                monthly_withdraw=Money(Decimal("1000"), TWD),
                annual_rate=Decimal("0.04"),
                months=-1,
            )

    def test_monotonic_when_withdrawal_exceeds_growth(self) -> None:
        paths = simulate_drawdown(
            corpus=Money(Decimal("100000"), TWD),
            monthly_withdraw=Money(Decimal("5000"), TWD),
            annual_rate=Decimal("0.01"),
            months=24,
        )
        # Balance non-increasing month-over-month
        for prev, curr in pairwise(paths):
            assert curr.amount <= prev.amount
