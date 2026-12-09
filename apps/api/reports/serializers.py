from rest_framework import serializers

from attachments.flags import has_files
from billing.models import Payment, PaymentMethod
from billing.services.rent_service import amount_ceiling
from core.money import WholeAmountField


def _at_least_one(value):
    if value is not None and value < 1:
        raise serializers.ValidationError("The amount must be at least 1.")
    return value


class MarkPaidSerializer(serializers.Serializer):
    invoice_id = serializers.IntegerField(required=False, allow_null=True)
    lease_id = serializers.IntegerField(required=False)
    period_start = serializers.DateField(required=False)
    amount = WholeAmountField(required=False, allow_null=True)
    payment_date = serializers.DateField(required=False)
    payment_method = serializers.ChoiceField(
        choices=PaymentMethod.choices, default=PaymentMethod.CASH
    )
    notes = serializers.CharField(required=False, allow_blank=True, max_length=1000, default="")

    def validate_amount(self, value):
        return _at_least_one(value)

    def validate(self, attrs):
        if not attrs.get("invoice_id") and not (
            attrs.get("lease_id") and attrs.get("period_start")
        ):
            raise serializers.ValidationError("Give invoice_id, or lease_id and period_start.")
        return attrs


class RecordedPaymentSerializer(serializers.ModelSerializer):
    """A payment as the Payments screen shows it. Only the correctable fields are writable."""

    amount = WholeAmountField()
    tenant = serializers.CharField(source="lease.tenant.display_name", read_only=True)
    unit = serializers.CharField(source="lease.unit.name", read_only=True)
    property = serializers.CharField(source="lease.unit.building.name", read_only=True)
    recorded_by = serializers.CharField(source="created_by.username", read_only=True)
    periods = serializers.SerializerMethodField()
    has_files = serializers.SerializerMethodField()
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
            "has_files",
            "max_amount",
            "recorded_by",
            "created_at",
        ]
        read_only_fields = ["id", "currency", "created_at"]

    def validate_amount(self, value):
        return _at_least_one(value)

    def get_periods(self, payment):
        invoices = sorted(
            (a.invoice for a in payment.allocations.all()), key=lambda i: i.period_start
        )
        return [{"start": str(i.period_start), "end": str(i.period_end)} for i in invoices]

    def get_has_files(self, payment):
        return has_files(payment)

    def get_max_amount(self, payment):
        ceiling = amount_ceiling(payment)
        return None if ceiling is None else f"{ceiling:.2f}"
