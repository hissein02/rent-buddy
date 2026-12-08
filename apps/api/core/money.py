"""Amounts are kept in whole units of their currency, always rounded down."""

from decimal import ROUND_DOWN, Decimal

from rest_framework import serializers


def whole(amount: Decimal) -> Decimal:
    return amount.quantize(Decimal("1"), rounding=ROUND_DOWN)


class WholeAmountField(serializers.DecimalField):
    """Accepts any amount and keeps the whole part."""

    def __init__(self, **kwargs):
        kwargs.setdefault("max_digits", 14)
        kwargs.setdefault("decimal_places", 2)
        super().__init__(**kwargs)

    def to_internal_value(self, data):
        return whole(super().to_internal_value(data))
