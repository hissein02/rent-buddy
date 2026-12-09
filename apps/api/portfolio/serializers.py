from rest_framework import serializers

from attachments.flags import has_files
from core.scoping import ScopedRelationsMixin, scope_owners, scope_properties

from .models import Owner, Property, Unit


class OwnerSerializer(ScopedRelationsMixin, serializers.ModelSerializer):
    hidden_from_standard = ("notes",)

    display_name = serializers.ReadOnlyField()
    account_username = serializers.CharField(
        source="account.username", read_only=True, default=None
    )

    class Meta:
        model = Owner
        fields = [
            "id",
            "first_name",
            "last_name",
            "company_name",
            "is_company",
            "email",
            "phone",
            "address",
            "notes",
            "display_name",
            "account_username",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["id", "created_at", "updated_at"]


class OwnerAccessSerializer(serializers.Serializer):
    username = serializers.CharField(max_length=150)
    password = serializers.CharField(write_only=True, min_length=8)


class PropertySerializer(ScopedRelationsMixin, serializers.ModelSerializer):
    scoped_relations = {"owner": scope_owners}

    owner_name = serializers.CharField(source="owner.display_name", read_only=True)
    full_address = serializers.ReadOnlyField()
    unit_count = serializers.SerializerMethodField()
    has_files = serializers.SerializerMethodField()

    class Meta:
        model = Property
        fields = [
            "id",
            "name",
            "property_type",
            "owner",
            "owner_name",
            "address_line1",
            "address_line2",
            "city",
            "country",
            "postal_code",
            "full_address",
            "description",
            "unit_count",
            "has_files",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["id", "created_at", "updated_at"]

    def get_has_files(self, obj):
        return has_files(obj)

    def get_unit_count(self, obj):
        return obj.units.filter(is_active=True).count()


class UnitSerializer(ScopedRelationsMixin, serializers.ModelSerializer):
    scoped_relations = {"building": scope_properties}

    property_name = serializers.CharField(source="building.name", read_only=True)
    is_occupied = serializers.ReadOnlyField()
    has_files = serializers.SerializerMethodField()

    class Meta:
        model = Unit
        fields = [
            "id",
            "building",
            "property_name",
            "name",
            "unit_type",
            "floor",
            "surface_area",
            "description",
            "is_active",
            "is_occupied",
            "has_files",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["id", "created_at", "updated_at"]

    def validate_is_active(self, value):
        unit = self.instance
        if unit and unit.is_active and not value:
            from tenants.models import LeaseStatus

            if unit.leases.filter(status=LeaseStatus.ACTIVE).exists():
                raise serializers.ValidationError(
                    "This unit has a current or upcoming lease. End the lease first."
                )
        return value

    def get_has_files(self, obj):
        return has_files(obj)
