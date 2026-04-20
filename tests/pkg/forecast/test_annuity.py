"""Tests for pkg.forecast.annuity."""

from decimal import Decimal
from itertools import pairwise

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

    def test_int_rate_raises_type_error(self) -> None:
        with pytest.raises(TypeError, match="must be Decimal"):
            fv_annuity(pmt=Money(Decimal("100"), TWD), monthly_rate=0, months=12)  # type: ignore[arg-type]


from pkg.forecast.annuity import fv_with_principal  # noqa: E402


class TestFvWithPrincipal:
    def test_zero_months_returns_pv(self) -> None:
        pv = Money(Decimal("1000"), TWD)
        result = fv_with_principal(
            pv=pv,
            pmt=Money(Decimal("100"), TWD),
            monthly_rate=Decimal("0.005"),
            months=0,
        )
        assert result == pv

    def test_known_value(self) -> None:
        # Legacy: 1000*(1.005)**12 + 100*((1.005)**12-1)/0.005 = 2295.234...
        result = fv_with_principal(
            pv=Money(Decimal("1000"), TWD),
            pmt=Money(Decimal("100"), TWD),
            monthly_rate=Decimal("0.005"),
            months=12,
        )
        assert abs(result.amount - Decimal("2295.2340")) < Decimal("0.01")

    def test_currency_mismatch_raises(self) -> None:
        with pytest.raises(ValueError, match="currency mismatch"):
            fv_with_principal(
                pv=Money(Decimal("1000"), "TWD"),
                pmt=Money(Decimal("100"), "USD"),
                monthly_rate=Decimal("0.005"),
                months=12,
            )

    def test_zero_rate_linear(self) -> None:
        result = fv_with_principal(
            pv=Money(Decimal("1000"), TWD),
            pmt=Money(Decimal("100"), TWD),
            monthly_rate=Decimal("0"),
            months=12,
        )
        assert result == Money(Decimal("2200"), TWD)

    def test_negative_months_raises(self) -> None:
        with pytest.raises(ValueError, match="months must be >= 0"):
            fv_with_principal(
                pv=Money(Decimal("1000"), TWD),
                pmt=Money(Decimal("100"), TWD),
                monthly_rate=Decimal("0.005"),
                months=-1,
            )

    def test_int_rate_raises_type_error(self) -> None:
        with pytest.raises(TypeError, match="must be Decimal"):
            fv_with_principal(
                pv=Money(Decimal("1000"), TWD),
                pmt=Money(Decimal("100"), TWD),
                monthly_rate=0,  # type: ignore[arg-type]
                months=12,
            )


from pkg.forecast.annuity import solve_pmt_for_target_fv  # noqa: E402


class TestSolvePmtForTargetFv:
    def test_solve_round_trips_with_fv_with_principal(self) -> None:
        pv = Money(Decimal("10000"), TWD)
        target = Money(Decimal("100000"), TWD)
        rate = Decimal("0.005")
        months = 120
        pmt = solve_pmt_for_target_fv(fv_target=target, pv=pv, monthly_rate=rate, months=months)
        # Plugging pmt back into fv_with_principal should recover target (within quant drift)
        back = fv_with_principal(pv=pv, pmt=pmt, monthly_rate=rate, months=months)
        assert abs(back.amount - target.amount) < Decimal("0.01")

    def test_zero_months_raises(self) -> None:
        with pytest.raises(ValueError, match="months must be > 0"):
            solve_pmt_for_target_fv(
                fv_target=Money(Decimal("100000"), TWD),
                pv=Money(Decimal("10000"), TWD),
                monthly_rate=Decimal("0.005"),
                months=0,
            )

    def test_negative_months_raises(self) -> None:
        with pytest.raises(ValueError, match="months must be > 0"):
            solve_pmt_for_target_fv(
                fv_target=Money(Decimal("100000"), TWD),
                pv=Money(Decimal("10000"), TWD),
                monthly_rate=Decimal("0.005"),
                months=-5,
            )

    def test_currency_mismatch_raises(self) -> None:
        with pytest.raises(ValueError, match="currency mismatch"):
            solve_pmt_for_target_fv(
                fv_target=Money(Decimal("100000"), "USD"),
                pv=Money(Decimal("10000"), "TWD"),
                monthly_rate=Decimal("0.005"),
                months=120,
            )

    def test_zero_rate_is_linear(self) -> None:
        # Target = pv + pmt*n  →  pmt = (target - pv)/n
        pmt = solve_pmt_for_target_fv(
            fv_target=Money(Decimal("2200"), TWD),
            pv=Money(Decimal("1000"), TWD),
            monthly_rate=Decimal("0"),
            months=12,
        )
        assert pmt == Money(Decimal("100"), TWD)

    def test_int_rate_raises_type_error(self) -> None:
        with pytest.raises(TypeError, match="must be Decimal"):
            solve_pmt_for_target_fv(
                fv_target=Money(Decimal("100000"), TWD),
                pv=Money(Decimal("10000"), TWD),
                monthly_rate=0,  # type: ignore[arg-type]
                months=120,
            )


from pkg.forecast.annuity import simulate_growth  # noqa: E402


class TestSimulateGrowth:
    def test_zero_months_returns_pv_only(self) -> None:
        pv = Money(Decimal("1000"), TWD)
        assert simulate_growth(
            pv=pv,
            pmt=Money(Decimal("100"), TWD),
            monthly_rate=Decimal("0.005"),
            months=0,
        ) == [pv]

    def test_length_is_months_plus_one(self) -> None:
        paths = simulate_growth(
            pv=Money(Decimal("1000"), TWD),
            pmt=Money(Decimal("100"), TWD),
            monthly_rate=Decimal("0.005"),
            months=12,
        )
        assert len(paths) == 13

    def test_first_element_is_pv(self) -> None:
        pv = Money(Decimal("1000"), TWD)
        paths = simulate_growth(
            pv=pv,
            pmt=Money(Decimal("100"), TWD),
            monthly_rate=Decimal("0.005"),
            months=12,
        )
        assert paths[0] == pv

    def test_last_element_matches_fv_with_principal(self) -> None:
        pv = Money(Decimal("1000"), TWD)
        pmt = Money(Decimal("100"), TWD)
        i = Decimal("0.005")
        n = 12
        paths = simulate_growth(pv=pv, pmt=pmt, monthly_rate=i, months=n)
        closed = fv_with_principal(pv=pv, pmt=pmt, monthly_rate=i, months=n)
        assert abs(paths[-1].amount - closed.amount) < Decimal("0.01")

    def test_monotonic_non_decreasing_under_positive_rate(self) -> None:
        paths = simulate_growth(
            pv=Money(Decimal("1000"), TWD),
            pmt=Money(Decimal("100"), TWD),
            monthly_rate=Decimal("0.005"),
            months=24,
        )
        for prev, curr in pairwise(paths):
            assert curr.amount >= prev.amount

    def test_annuity_due_vs_ordinary_diverges(self) -> None:
        pv = Money(Decimal("1000"), TWD)
        pmt = Money(Decimal("100"), TWD)
        i = Decimal("0.005")
        ordinary = simulate_growth(pv=pv, pmt=pmt, monthly_rate=i, months=24, due=False)
        due = simulate_growth(pv=pv, pmt=pmt, monthly_rate=i, months=24, due=True)
        # Annuity-due ends higher (deposit earns interest for one extra period)
        assert due[-1].amount > ordinary[-1].amount

    def test_currency_mismatch_raises(self) -> None:
        with pytest.raises(ValueError, match="currency mismatch"):
            simulate_growth(
                pv=Money(Decimal("1000"), "TWD"),
                pmt=Money(Decimal("100"), "USD"),
                monthly_rate=Decimal("0.005"),
                months=12,
            )

    def test_negative_months_raises(self) -> None:
        with pytest.raises(ValueError, match="months must be >= 0"):
            simulate_growth(
                pv=Money(Decimal("1000"), TWD),
                pmt=Money(Decimal("100"), TWD),
                monthly_rate=Decimal("0.005"),
                months=-1,
            )

    def test_int_rate_raises_type_error(self) -> None:
        with pytest.raises(TypeError, match="must be Decimal"):
            simulate_growth(
                pv=Money(Decimal("1000"), TWD),
                pmt=Money(Decimal("100"), TWD),
                monthly_rate=0,  # type: ignore[arg-type]
                months=12,
            )

    def test_no_drift_over_600_months(self) -> None:
        """Regression pin for spec §6.7: quantized Decimal loop stays close
        to the closed-form FV over 50 years (600 months)."""
        pv = Money(Decimal("1000"), TWD)
        pmt = Money(Decimal("100"), TWD)
        i = Decimal("0.005")
        n = 600
        paths = simulate_growth(pv=pv, pmt=pmt, monthly_rate=i, months=n)
        closed = fv_with_principal(pv=pv, pmt=pmt, monthly_rate=i, months=n)
        # Per-step quantize rounding over 600 steps: drift bounded by 0.01 * 600
        # but in practice far less because rounding is symmetric (banker's).
        assert abs(paths[-1].amount - closed.amount) < Decimal("1.00")
