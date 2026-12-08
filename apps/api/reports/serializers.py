from decimal import Decimal

from rest_framework import serializers

from billing.models import PaymentMethod


class MarkPaidSerializer(serializers.Serializer):
    invoice_id = serializers.IntegerField(required=False, allow_null=True)
    lease_id = serializers.IntegerField(required=False)
    period_start = serializers.DateField(required=False)
    amount = serializers.DecimalField(
        max_digits=14, decimal_places=2, required=False, allow_null=True,
        min_value=Decimal("0.01"),
    )
    payment_date = serializers.DateField(required=False)
    payment_method = serializers.ChoiceField(
        choices=PaymentMethod.choices, default=PaymentMethod.CASH
    )

    def validate(self, attrs):
        if not attrs.get("invoice_id") and not (attrs.get("lease_id") and attrs.get("period_start")):
            raise serializers.ValidationError("Give invoice_id, or lease_id and period_start.")
        return attrs
