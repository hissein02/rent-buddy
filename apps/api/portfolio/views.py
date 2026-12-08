from django.contrib.auth import get_user_model
from django.db import transaction
from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import ValidationError
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework_simplejwt.token_blacklist.models import BlacklistedToken, OutstandingToken

from core.mixins import AuditedDestroyMixin
from core.models import Role
from core.permissions import CanWriteManagerDelete, IsAdminRole, NotOwnerAccount
from core.scoping import scope_owners, scope_properties, scope_units
from .filters import PropertyFilter, UnitFilter
from .models import Owner, Property, Unit
from .serializers import (
    OwnerAccessSerializer,
    OwnerSerializer,
    PropertySerializer,
    PropertyDetailSerializer,
    UnitSerializer,
)


class OwnerViewSet(AuditedDestroyMixin, viewsets.ModelViewSet):
    queryset = Owner.objects.all()
    serializer_class = OwnerSerializer
    permission_classes = [IsAuthenticated, CanWriteManagerDelete]
    search_fields = ["first_name", "last_name", "company_name", "email", "phone"]
    ordering_fields = ["last_name", "company_name", "created_at"]
    ordering = ["last_name"]
    owner_access = True

    def get_queryset(self):
        return scope_owners(super().get_queryset().select_related("account"), self.request.user)

    def get_permissions(self):
        # Owner accounts may edit their own details, not add or remove owners.
        if self.action in ("create", "destroy"):
            return [*super().get_permissions(), NotOwnerAccount()]
        return super().get_permissions()

    @action(
        detail=True,
        methods=["post", "delete"],
        url_path="access",
        permission_classes=[IsAuthenticated, IsAdminRole],
    )
    def access(self, request, pk=None):
        """Create or reset (POST), or revoke (DELETE), this owner's login."""
        owner = self.get_object()
        User = get_user_model()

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
            account = User.objects.filter(username=username).first()
            if account and account.role != Role.OWNER:
                raise ValidationError({"username": "This username belongs to a staff account."})
            account = account or User(username=username, role=Role.OWNER)
            account.is_active = True
            account.set_password(serializer.validated_data["password"])
            account.save()
            for token in OutstandingToken.objects.filter(user=account):
                BlacklistedToken.objects.get_or_create(token=token)
            owner.account = account
            owner.save(update_fields=["account", "updated_at"])

        return Response(self.get_serializer(owner).data)


class PropertyViewSet(AuditedDestroyMixin, viewsets.ModelViewSet):
    queryset = Property.objects.select_related("owner").all()
    permission_classes = [IsAuthenticated, CanWriteManagerDelete]
    filterset_class = PropertyFilter
    search_fields = ["name", "address_line1", "city"]
    ordering_fields = ["name", "city", "created_at"]
    ordering = ["name"]
    owner_access = True

    def get_queryset(self):
        return scope_properties(super().get_queryset(), self.request.user)

    def get_serializer_class(self):
        if self.action == "retrieve":
            return PropertyDetailSerializer
        return PropertySerializer

    @action(detail=True, methods=["get"], url_path="units")
    def units(self, request, pk=None):
        prop = self.get_object()
        units = prop.units.filter(is_active=True)
        serializer = UnitSerializer(units, many=True)
        return Response(serializer.data)


class UnitViewSet(AuditedDestroyMixin, viewsets.ModelViewSet):
    queryset = Unit.objects.select_related("building", "building__owner").all()
    serializer_class = UnitSerializer
    permission_classes = [IsAuthenticated, CanWriteManagerDelete]
    filterset_class = UnitFilter
    search_fields = ["name", "building__name"]
    ordering_fields = ["name", "building__name", "created_at"]
    ordering = ["building__name", "name"]
    owner_access = True

    def get_queryset(self):
        return scope_units(super().get_queryset(), self.request.user)
