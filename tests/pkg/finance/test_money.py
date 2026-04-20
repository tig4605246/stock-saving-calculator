"""Tests for pkg.finance.money.Money construction & validation."""
from decimal import Decimal

import pytest

from pkg.finance.money import Money


class TestMoneyConstruction:
    def test_stores_decimal_amount_and_currency(self) -> None:
        m = Money(Decimal("100"), "TWD")
        assert m.amount == Decimal("100.0000")
        assert m.currency == "TWD"

    def test_quantizes_to_four_decimal_places(self) -> None:
        m = Money(Decimal("100.123456789"), "USD")
        assert m.amount == Decimal("100.1235")

    def test_rejects_float_amount(self) -> None:
        with pytest.raises(TypeError, match="must be Decimal"):
            Money(100.0, "USD")  # type: ignore[arg-type]

    def test_rejects_int_amount(self) -> None:
        with pytest.raises(TypeError, match="must be Decimal"):
            Money(100, "USD")  # type: ignore[arg-type]

    def test_rejects_unknown_currency(self) -> None:
        with pytest.raises(ValueError, match="unknown currency"):
            Money(Decimal("100"), "XYZ")

    def test_accepts_all_iso_currencies_in_allowlist(self) -> None:
        for code in ("TWD", "USD", "JPY", "EUR", "GBP", "HKD", "CNY"):
            assert Money(Decimal("1"), code).currency == code

    def test_is_frozen(self) -> None:
        m = Money(Decimal("100"), "TWD")
        with pytest.raises(Exception):  # dataclasses.FrozenInstanceError
            m.amount = Decimal("200")  # type: ignore[misc]

    def test_is_hashable(self) -> None:
        m = Money(Decimal("100"), "TWD")
        assert hash(m) == hash(m)
        assert {m, m} == {m}

    def test_equality_requires_same_amount_and_currency(self) -> None:
        assert Money(Decimal("100"), "TWD") == Money(Decimal("100"), "TWD")
        assert Money(Decimal("100"), "TWD") != Money(Decimal("100"), "USD")
        assert Money(Decimal("100"), "TWD") != Money(Decimal("200"), "TWD")


class TestMoneyArithmetic:
    def test_add_same_currency(self) -> None:
        assert Money(Decimal("100"), "TWD") + Money(Decimal("50"), "TWD") == Money(
            Decimal("150"), "TWD"
        )

    def test_add_rejects_currency_mismatch(self) -> None:
        with pytest.raises(ValueError, match="currency mismatch"):
            Money(Decimal("100"), "TWD") + Money(Decimal("50"), "USD")

    def test_sub_same_currency(self) -> None:
        assert Money(Decimal("100"), "TWD") - Money(Decimal("30"), "TWD") == Money(
            Decimal("70"), "TWD"
        )

    def test_sub_rejects_currency_mismatch(self) -> None:
        with pytest.raises(ValueError, match="currency mismatch"):
            Money(Decimal("100"), "TWD") - Money(Decimal("30"), "USD")

    def test_mul_by_decimal(self) -> None:
        assert Money(Decimal("100"), "TWD") * Decimal("1.5") == Money(
            Decimal("150"), "TWD"
        )

    def test_mul_rejects_int(self) -> None:
        with pytest.raises(TypeError, match="scalar must be Decimal"):
            Money(Decimal("100"), "TWD") * 2  # type: ignore[operator]

    def test_mul_rejects_float(self) -> None:
        with pytest.raises(TypeError, match="scalar must be Decimal"):
            Money(Decimal("100"), "TWD") * 1.5  # type: ignore[operator]

    def test_add_rejects_non_money(self) -> None:
        with pytest.raises(TypeError):
            Money(Decimal("100"), "TWD") + Decimal("50")  # type: ignore[operator]
