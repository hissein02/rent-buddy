from decimal import Decimal

from rest_framework import serializers

from billing.models import Payment, PaymentMethod
from billing.services.rent_service import amount_ceiling


class MarkPaidSerializer(serializers.Serializer):
    invoice_id = serializers.IntegerField(required=False, allow_null=True)
    lease_id = serializers.IntegerField(required=False)
    period_start = serializers.DateField(required=False)
    amount = serializers.DecimalField(
        max_digits=14,
        decimal_places=2,
        required=False,
        allow_null=True,
        min_value=Decimal("0.01"),
    )
    payment_date = serializers.DateField(required=False)
    payment_method = serializers.ChoiceField(
        choices=PaymentMethod.choices, default=PaymentMethod.CASH
    )

    def validate(self, attrs):
        if not attrs.get("invoice_id") and not (
            attrs.get("lease_id") and attrs.get("period_start")
        ):
            raise serializers.ValidationError("Give invoice_id, or lease_id and period_start.")
        return attrs


class RecordedPaymentSerializer(serializers.ModelSerializer):
    """A payment as the Payments screen shows it. Only the correctable fields are writable."""

    amount = serializers.DecimalField(max_digits=14, decimal_places=2, min_value=Decimal("0.01"))
    tenant = serializers.CharField(source="lease.tenant.display_name", read_only=True)
    unit = serializers.CharField(source="lease.unit.name", read_only=True)
    property = serializers.CharField(source="lease.unit.building.name", read_only=True)
    recorded_by = serializers.CharField(source="created_by.username", read_only=True)
    periods = serializers.SerializerMethodField()
    max_amount = serializers.SerializerMethodField()

    class Meta:
        model = Payment
        fields = [
            "id",
            "amount",
            "currency",
            "payment_date",
            "payment_method",
            "notes",
            "tenant",
            "unit",
            "property",
            "periods",
            "max_amount",
            "recorded_by",
            "created_at",
        ]
        read_only_fields = ["id", "currency", "created_at"]

    def get_periods(self, payment):
        return sorted(str(a.invoice.period_start) for a in payment.allocations.all())

    def get_max_amount(self, payment):
        ceiling = amount_ceiling(payment)
        return None if ceiling is None else f"{ceiling:.2f}"
