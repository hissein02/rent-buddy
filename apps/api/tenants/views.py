from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import PermissionDenied
from rest_framework.permissions import SAFE_METHODS, IsAuthenticated
from rest_framework.response import Response

from attachments.flags import annotate_files
from core.mixins import AuditedDestroyMixin
from core.permissions import IsAdminRole
from core.scoping import is_standard, scope_leases, scope_tenants

from .filters import LeaseFilter
from .models import Lease, Tenant
from .serializers import (
    LeaseForceDeleteSerializer,
    LeaseSerializer,
    LeaseTerminateSerializer,
    TenantSerializer,
)
from .services import (
    activate_lease,
    close_ended_leases,
    expire_lease,
    force_delete_lease,
    get_lease_deletion_plan,
    reopen_if_extended,
    terminate_lease,
)


class TenantViewSet(AuditedDestroyMixin, viewsets.ModelViewSet):
    queryset = Tenant.objects.all()
    serializer_class = TenantSerializer
    permission_classes = [IsAuthenticated]
    search_fields = ["first_name", "last_name", "company_name", "email", "phone"]
    ordering_fields = ["last_name", "company_name", "created_at"]
    ordering = ["last_name"]
    standard_access = True

    def get_queryset(self):
        return scope_tenants(annotate_files(super().get_queryset(), "tenant"), self.request.user)

    def check_object_permissions(self, request, obj):
        super().check_object_permissions(request, obj)
        # A tenant who also rents from someone else is read-only for an owner.
        if is_standard(request.user) and request.method not in SAFE_METHODS:
            if obj.leases.exclude(unit__building__owner__account=request.user).exists():
                raise PermissionDenied("This tenant also rents from another owner.")


class LeaseViewSet(AuditedDestroyMixin, viewsets.ModelViewSet):
    queryset = Lease.objects.select_related("unit__building", "tenant", "created_by").all()
    serializer_class = LeaseSerializer
    permission_classes = [IsAuthenticated]
    filterset_class = LeaseFilter
    search_fields = [
        "tenant__first_name",
        "tenant__last_name",
        "tenant__company_name",
        "unit__name",
    ]
    ordering_fields = ["start_date", "end_date", "rent_unit_price", "created_at"]
    ordering = ["-created_at"]
    standard_access = True

    def get_queryset(self):
        return scope_leases(annotate_files(super().get_queryset(), "lease"), self.request.user)

    def list(self, request, *args, **kwargs):
        # Close what ended since the scheduled job last ran, so the list is current.
        close_ended_leases(request.user, self.get_queryset())
        return super().list(request, *args, **kwargs)

    def perform_update(self, serializer):
        old_end = serializer.instance.end_date
        lease = serializer.save()
        if lease.end_date != old_end:
            reopen_if_extended(lease)

    @action(
        detail=True,
        methods=["post"],
        url_path="activate",
        permission_classes=[IsAuthenticated],
    )
    def activate(self, request, pk=None):
        lease = self.get_object()
        result = activate_lease(lease, request.user)
        return Response(LeaseSerializer(result, context={"request": request}).data)

    @action(
        detail=True,
        methods=["post"],
        url_path="expire",
        permission_classes=[IsAuthenticated],
    )
    def expire(self, request, pk=None):
        lease = self.get_object()
        result = expire_lease(lease, request.user)
        return Response(LeaseSerializer(result, context={"request": request}).data)

    @action(
        detail=True,
        methods=["post"],
        url_path="terminate",
        permission_classes=[IsAuthenticated],
    )
    def terminate(self, request, pk=None):
        lease = self.get_object()
        serializer = LeaseTerminateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        result = terminate_lease(
            lease,
            reason=serializer.validated_data["reason"],
            termination_date=serializer.validated_data["termination_date"],
            actor=request.user,
        )
        return Response(LeaseSerializer(result, context={"request": request}).data)

    @action(
        detail=True,
        methods=["get"],
        url_path="deletion-preview",
        permission_classes=[IsAuthenticated, IsAdminRole],
    )
    def deletion_preview(self, request, pk=None):
        """What a force delete would destroy. Read-only — changes nothing."""
        return Response(get_lease_deletion_plan(self.get_object()))

    @action(
        detail=True,
        methods=["delete"],
        url_path="force-delete",
        permission_classes=[IsAuthenticated, IsAdminRole],
    )
    def force_delete(self, request, pk=None):
        """Delete the lease and every financial record attached to it.

        Deliberately separate from the normal delete: that one is blocked by
        PROTECT so posted invoices and payments get voided rather than removed.
        """
        lease = self.get_object()
        serializer = LeaseForceDeleteSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        plan = force_delete_lease(
            lease, actor=request.user, reason=serializer.validated_data.get("reason", "")
        )
        return Response(plan, status=status.HTTP_200_OK)
