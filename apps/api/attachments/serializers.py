import os

from django.conf import settings

from rest_framework import serializers

from billing.models import Invoice, PaymentStatus
from core.scoping import (
    ScopedRelationsMixin,
    is_standard,
    scope_invoices,
    scope_leases,
    scope_payments,
    scope_properties,
    scope_tenants,
    scope_units,
)

from .content import matches_extension
from .images import CONVERTED, convert_to_jpeg
from .models import TARGETS, Attachment, is_previewable


class AttachmentSerializer(ScopedRelationsMixin, serializers.ModelSerializer):
    scoped_relations = {
        "lease": scope_leases,
        "payment": scope_payments,
        "invoice": scope_invoices,
        "tenant": scope_tenants,
        "property": scope_properties,
        "unit": scope_units,
    }

    # A rent period, for callers that know the period but not its payments: the
    # file goes to the latest payment made towards it.
    invoice = serializers.PrimaryKeyRelatedField(
        queryset=Invoice.objects.all(), required=False, write_only=True
    )

    author = serializers.CharField(source="created_by.username", read_only=True)
    can_delete = serializers.SerializerMethodField()
    previewable = serializers.SerializerMethodField()

    class Meta:
        model = Attachment
        fields = [
            "id",
            "lease",
            "payment",
            "invoice",
            "tenant",
            "property",
            "unit",
            "file",
            "name",
            "size",
            "previewable",
            "author",
            "can_delete",
            "created_at",
        ]
        read_only_fields = ["id", "name", "size", "created_at"]
        extra_kwargs = {"file": {"write_only": True}}

    def get_previewable(self, attachment):
        return is_previewable(attachment.name)

    def get_can_delete(self, attachment):
        user = self.context["request"].user
        return not is_standard(user) or attachment.created_by_id == user.pk

    def validate_file(self, file):
        extension = os.path.splitext(file.name)[1].lower().lstrip(".")
        if extension not in settings.ATTACHMENT_EXTENSIONS:
            allowed = ", ".join(sorted(settings.ATTACHMENT_EXTENSIONS))
            raise serializers.ValidationError(f"This type of file is not accepted. Use: {allowed}.")
        if file.size > settings.ATTACHMENT_MAX_BYTES:
            limit = settings.ATTACHMENT_MAX_BYTES // (1024 * 1024)
            raise serializers.ValidationError(f"The file is larger than {limit} MB.")
        if not matches_extension(file, extension):
            raise serializers.ValidationError(
                f"This file is not a valid .{extension} file. Its content does not match its type."
            )
        if extension in CONVERTED:
            try:
                return convert_to_jpeg(file)
            except ValueError as error:
                raise serializers.ValidationError(str(error)) from error
        return file

    def validate(self, attrs):
        invoice = attrs.pop("invoice", None)
        if invoice:
            payment = (
                invoice.allocations.filter(payment__status=PaymentStatus.POSTED)
                .order_by("-payment__created_at")
                .values_list("payment_id", flat=True)
                .first()
            )
            if payment is None:
                raise serializers.ValidationError("No payment has been recorded for this period.")
            attrs["payment_id"] = payment
        targets = [attrs.get(name) for name in (*TARGETS, "payment_id")]
        if sum(bool(t) for t in targets) != 1:
            raise serializers.ValidationError("A file is kept with exactly one record.")
        return attrs

    def create(self, validated_data):
        file = validated_data["file"]
        validated_data["name"] = os.path.basename(file.name)[:255]
        validated_data["size"] = file.size
        validated_data["created_by"] = self.context["request"].user
        return super().create(validated_data)
