"""Money value object — Decimal amount + ISO-4217 currency, frozen and hashable."""
from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal, ROUND_HALF_EVEN

__all__ = ["Money"]

_ISO_4217: frozenset[str] = frozenset({"TWD", "USD", "JPY", "EUR", "GBP", "HKD", "CNY"})
_MONEY_QUANT = Decimal("0.0001")


@dataclass(frozen=True, slots=True)
class Money:
    """Immutable monetary value.

    Attributes:
        amount: Decimal quantized to 4 decimal places (banker's rounding) on construction.
        currency: ISO-4217 alphabetic code from the project allowlist.

    Raises:
        TypeError: If ``amount`` is not a :class:`decimal.Decimal`.
        ValueError: If ``currency`` is not in the allowlist.
    """

    amount: Decimal
    currency: str

    def __post_init__(self) -> None:
        if not isinstance(self.amount, Decimal):
            raise TypeError(
                f"Money.amount must be Decimal, got {type(self.amount).__name__}"
            )
        if self.currency not in _ISO_4217:
            raise ValueError(f"unknown currency: {self.currency!r}")
        object.__setattr__(
            self,
            "amount",
            self.amount.quantize(_MONEY_QUANT, rounding=ROUND_HALF_EVEN),
        )
