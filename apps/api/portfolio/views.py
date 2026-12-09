from django.contrib.auth import get_user_model
from django.db import transaction

from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import ValidationError
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from attachments.flags import annotate_files
from core.mixins import AuditedDestroyMixin
from core.models import SYSTEM_USERNAME, Role
from core.permissions import IsAdminRole
from core.scoping import is_standard, scope_owners, scope_properties, scope_units
from core.sessions import end_sessions

from .models import Owner, Property, Unit
from .serializers import (
    OwnerAccessSerializer,
    OwnerSerializer,
    PropertySerializer,
    UnitSerializer,
)


class OwnerViewSet(AuditedDestroyMixin, viewsets.ModelViewSet):
    queryset = Owner.objects.all()
    serializer_class = OwnerSerializer
    permission_classes = [IsAuthenticated]
    search_fields = ["first_name", "last_name", "company_name", "email", "phone"]
    ordering_fields = ["last_name", "company_name", "created_at"]
    ordering = ["last_name"]
    standard_access = True

    def get_queryset(self):
        return scope_owners(super().get_queryset().select_related("account"), self.request.user)

    def get_permissions(self):
        # Anyone may add or edit an owner; removing one is for admins.
        if self.action == "destroy":
            return [*super().get_permissions(), IsAdminRole()]
        return super().get_permissions()

    def perform_create(self, serializer):
        # Otherwise a standard account would lose sight of what it just added.
        user = self.request.user
        serializer.save(account=user if is_standard(user) else None)

    @action(
        detail=True,
        methods=["post", "delete"],
        url_path="access",
        permission_classes=[IsAuthenticated, IsAdminRole],
    )
    def access(self, request, pk=None):
        """Create or reset (POST), or revoke (DELETE), this owner's login."""
        owner = self.get_object()
        users = get_user_model()

        with transaction.atomic():
            if request.method == "DELETE":
                account = owner.account
                owner.account = None
                owner.save(update_fields=["account", "updated_at"])
                if account and not account.owner_records.exists():
                    account.is_active = False
                    account.save(update_fields=["is_active"])
                return Response(status=status.HTTP_204_NO_CONTENT)

            serializer = OwnerAccessSerializer(data=request.data)
            serializer.is_valid(raise_exception=True)
            username = serializer.validated_data["username"]
            account = users.objects.filter(username=username).first()
            if username.lower() == SYSTEM_USERNAME:
                raise ValidationError({"username": "This username is reserved."})
            if account and account.role != Role.STANDARD:
                raise ValidationError({"username": "This username belongs to a staff account."})
            account = account or users(username=username, role=Role.STANDARD)
            account.is_active = True
            account.set_password(serializer.validated_data["password"])
            account.save()
            end_sessions(account)
            owner.account = account
            owner.save(update_fields=["account", "updated_at"])

        return Response(self.get_serializer(owner).data)


class PropertyViewSet(AuditedDestroyMixin, viewsets.ModelViewSet):
    queryset = Property.objects.select_related("owner").all()
    serializer_class = PropertySerializer
    permission_classes = [IsAuthenticated]
    search_fields = ["name", "address_line1", "city"]
    ordering_fields = ["name", "city", "created_at"]
    ordering = ["name"]
    standard_access = True

    def get_queryset(self):
        return scope_properties(
            annotate_files(super().get_queryset(), "property"), self.request.user
        )


class UnitViewSet(AuditedDestroyMixin, viewsets.ModelViewSet):
    queryset = Unit.objects.select_related("building", "building__owner").all()
    serializer_class = UnitSerializer
    permission_classes = [IsAuthenticated]
    filterset_fields = ["is_active"]
    search_fields = ["name", "building__name"]
    ordering_fields = ["name", "building__name", "created_at"]
    ordering = ["building__name", "name"]
    standard_access = True

    def get_queryset(self):
        return scope_units(annotate_files(super().get_queryset(), "unit"), self.request.user)
