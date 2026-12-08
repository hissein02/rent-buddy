from rest_framework import serializers

from core.money import WholeAmountField
from core.scoping import ScopedRelationsMixin, scope_tenants, scope_units

from .models import Lease, Tenant


class TenantSerializer(ScopedRelationsMixin, serializers.ModelSerializer):
    hidden_from_standard = ("notes",)

    display_name = serializers.ReadOnlyField()

    class Meta:
        model = Tenant
        fields = [
            "id",
            "first_name",
            "last_name",
            "company_name",
            "is_company",
            "email",
            "phone",
            "id_number",
            "address",
            "notes",
            "display_name",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["id", "created_at", "updated_at"]

    def create(self, validated_data):
        validated_data["created_by"] = self.context["request"].user
        return super().create(validated_data)


class LeaseSerializer(ScopedRelationsMixin, serializers.ModelSerializer):
    scoped_relations = {"unit": scope_units, "tenant": scope_tenants}
    hidden_from_standard = ("notes",)

    rent_unit_price = WholeAmountField(min_value=0)
    tenant_name = serializers.CharField(source="tenant.display_name", read_only=True)
    unit_name = serializers.CharField(source="unit.__str__", read_only=True)

    class Meta:
        model = Lease
        fields = [
            "id",
            "unit",
            "unit_name",
            "tenant",
            "tenant_name",
            "status",
            "start_date",
            "end_date",
            "rent_unit_price",
            "currency",
            "billing_interval_months",
            "notes",
            "created_by",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["id", "status", "created_by", "created_at", "updated_at"]

    def validate(self, attrs):
        start = attrs.get("start_date", getattr(self.instance, "start_date", None))
        end = attrs.get("end_date", getattr(self.instance, "end_date", None))
        if start and end and end < start:
            raise serializers.ValidationError(
                {"end_date": "The end date is before the start date."}
            )
        return attrs

    def create(self, validated_data):
        user = self.context["request"].user
        validated_data["created_by"] = user
        # Only when none was chosen for this lease.
        if "currency" not in self.initial_data:
            validated_data["currency"] = user.default_currency
        return super().create(validated_data)


class LeaseTerminateSerializer(serializers.Serializer):
    reason = serializers.CharField(min_length=1)
    termination_date = serializers.DateField()


class LeaseForceDeleteSerializer(serializers.Serializer):
    """Confirmation for the cascading delete. `confirm` must be explicit."""

    confirm = serializers.BooleanField()
    reason = serializers.CharField(required=False, allow_blank=True, default="")

    def validate_confirm(self, value):
        if not value:
            raise serializers.ValidationError("Must confirm the cascading delete.")
        return value
