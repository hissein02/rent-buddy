from rest_framework import serializers

from attachments.flags import has_files
from core.money import WholeAmountField
from core.scoping import ScopedRelationsMixin, scope_tenants, scope_units

from .models import Lease, Tenant
from .services import find_conflicting_lease


class TenantSerializer(ScopedRelationsMixin, serializers.ModelSerializer):
    hidden_from_standard = ("notes",)

    display_name = serializers.ReadOnlyField()
    has_files = serializers.SerializerMethodField()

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
            "has_files",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["id", "created_at", "updated_at"]

    def get_has_files(self, tenant):
        return has_files(tenant)

    def create(self, validated_data):
        validated_data["created_by"] = self.context["request"].user
        return super().create(validated_data)


class LeaseSerializer(ScopedRelationsMixin, serializers.ModelSerializer):
    scoped_relations = {"unit": scope_units, "tenant": scope_tenants}
    hidden_from_standard = ("notes",)

    rent_unit_price = WholeAmountField(min_value=0)
    tenant_name = serializers.CharField(source="tenant.display_name", read_only=True)
    unit_name = serializers.CharField(source="unit.__str__", read_only=True)
    has_files = serializers.SerializerMethodField()

    class Meta:
        model = Lease
        fields = [
            "id",
            "unit",
            "unit_name",
            "tenant",
            "tenant_name",
            "status",
            "has_files",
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

    def get_has_files(self, lease):
        return has_files(lease)

    def validate(self, attrs):
        start = attrs.get("start_date", getattr(self.instance, "start_date", None))
        end = attrs.get("end_date", getattr(self.instance, "end_date", None))
        if start and end and end < start:
            raise serializers.ValidationError(
                {"end_date": "The end date is before the start date."}
            )
        unit = attrs.get("unit")
        # A retired unit takes no new lease; moving an old lease's dates is still fine.
        if unit and not unit.is_active and (not self.instance or unit != self.instance.unit):
            raise serializers.ValidationError({"unit": "This unit is inactive."})
        self._check_no_overlap(attrs, start, end)
        return attrs

    def _check_no_overlap(self, attrs, start, end):
        """A unit holds one lease at a time; dates of different leases may not overlap."""
        instance = self.instance
        unit = attrs.get("unit", instance.unit if instance else None)
        if instance and (unit, start, end) == (
            instance.unit,
            instance.start_date,
            instance.end_date,
        ):
            return  # nothing about the dates changed
        if not (unit and start):
            return
        other = find_conflicting_lease(unit.pk, start, end, instance.pk if instance else None)
        if not other:
            return
        until = other.end_date.isoformat() if other.end_date else "no end date"
        message = (
            f"This unit already has a lease from {other.start_date.isoformat()} to {until}. "
            "Leases on one unit cannot overlap."
        )
        # Point at the date the user can fix: the start if it lands inside the other lease.
        inside = other.start_date <= start and (other.end_date is None or start <= other.end_date)
        raise serializers.ValidationError({"start_date" if inside else "end_date": message})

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
