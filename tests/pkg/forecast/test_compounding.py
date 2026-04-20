"""Tests for pkg.forecast.compounding.annual_to_monthly_rate."""

from decimal import Decimal

import pytest

from pkg.forecast.compounding import annual_to_monthly_rate


class TestAnnualToMonthlyRate:
    def test_zero_annual_rate_is_zero_monthly(self) -> None:
        assert annual_to_monthly_rate(Decimal("0")) == Decimal("0")

    def test_seven_percent_annual(self) -> None:
        # Legacy float: (1.07) ** (1/12) - 1 = 0.0056541453828...
        result = annual_to_monthly_rate(Decimal("0.07"))
        assert abs(result - Decimal("0.00565414538")) < Decimal("1e-9")

    def test_four_percent_annual(self) -> None:
        # (1.04) ** (1/12) - 1 = 0.003273739...
        result = annual_to_monthly_rate(Decimal("0.04"))
        assert abs(result - Decimal("0.00327373978")) < Decimal("1e-9")

    def test_rejects_float(self) -> None:
        with pytest.raises(TypeError):
            annual_to_monthly_rate(0.07)  # type: ignore[arg-type]

    def test_rejects_int(self) -> None:
        with pytest.raises(TypeError):
            annual_to_monthly_rate(7)  # type: ignore[arg-type]

    def test_negative_annual_rate_rejected(self) -> None:
        with pytest.raises(ValueError, match="annual_rate must be > -1"):
            annual_to_monthly_rate(Decimal("-1.5"))
