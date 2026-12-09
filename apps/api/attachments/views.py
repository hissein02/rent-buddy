import mimetypes

from django.db.models import Q
from django.http import FileResponse

from rest_framework import mixins, viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import PermissionDenied, ValidationError
from rest_framework.parsers import FormParser, MultiPartParser
from rest_framework.permissions import IsAuthenticated

from billing.models import Payment
from core.mixins import AuditedDestroyMixin
from core.scoping import (
    is_standard,
    scope_leases,
    scope_payments,
    scope_properties,
    scope_tenants,
    scope_units,
)
from portfolio.models import Property, Unit
from tenants.models import Lease, Tenant

from .filters import AttachmentFilter
from .models import Attachment, is_previewable
from .serializers import AttachmentSerializer


class AttachmentViewSet(
    AuditedDestroyMixin,
    mixins.CreateModelMixin,
    mixins.ListModelMixin,
    mixins.RetrieveModelMixin,
    mixins.DestroyModelMixin,
    viewsets.GenericViewSet,
):
    queryset = Attachment.objects.select_related("created_by")
    serializer_class = AttachmentSerializer
    permission_classes = [IsAuthenticated]
    parser_classes = [MultiPartParser, FormParser]
    filterset_class = AttachmentFilter
    standard_access = True

    def get_queryset(self):
        qs = super().get_queryset()
        user = self.request.user
        if not is_standard(user):
            return qs
        return qs.filter(
            Q(lease__in=scope_leases(Lease.objects.all(), user))
            | Q(payment__in=scope_payments(Payment.objects.all(), user))
            | Q(tenant__in=scope_tenants(Tenant.objects.all(), user))
            | Q(property__in=scope_properties(Property.objects.all(), user))
            | Q(unit__in=scope_units(Unit.objects.all(), user))
        )

    def check_object_permissions(self, request, obj):
        super().check_object_permissions(request, obj)
        if request.method == "DELETE" and is_standard(request.user):
            if obj.created_by_id != request.user.pk:
                raise PermissionDenied("You can only delete files you added.")

    def _file(self, attachment, inline):
        content_type = mimetypes.guess_type(attachment.name)[0] or "application/octet-stream"
        response = FileResponse(
            attachment.file.open("rb"),
            as_attachment=not inline,
            filename=attachment.name,
            content_type=content_type,
        )
        response["X-Content-Type-Options"] = "nosniff"
        return response

    @action(detail=True, methods=["get"])
    def download(self, request, pk=None):
        return self._file(self.get_object(), inline=False)

    @action(detail=True, methods=["get"])
    def preview(self, request, pk=None):
        """Show the file in the browser. Only for PDFs and images; the rest is download-only."""
        attachment = self.get_object()
        if not is_previewable(attachment.name):
            raise ValidationError("This kind of file can only be downloaded.")
        return self._file(attachment, inline=True)
