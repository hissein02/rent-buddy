from django.db.models import Q
from rest_framework import viewsets
from rest_framework.exceptions import PermissionDenied
from rest_framework.permissions import SAFE_METHODS, IsAuthenticated

from core.mixins import AuditedDestroyMixin
from core.permissions import CanWriteManagerDelete
from core.scoping import is_owner
from .models import Note
from .serializers import NoteSerializer


class NoteViewSet(AuditedDestroyMixin, viewsets.ModelViewSet):
    queryset = Note.objects.select_related("created_by")
    serializer_class = NoteSerializer
    permission_classes = [IsAuthenticated, CanWriteManagerDelete]
    filterset_fields = ["property", "lease", "category"]
    search_fields = ["body"]
    owner_access = True

    def get_queryset(self):
        qs = super().get_queryset()
        user = self.request.user
        if not is_owner(user):
            return qs
        theirs = Q(property__owner__account=user) | Q(lease__unit__building__owner__account=user)
        return qs.filter(theirs, Q(shared_with_owner=True) | Q(created_by=user))

    def check_object_permissions(self, request, obj):
        super().check_object_permissions(request, obj)
        if is_owner(request.user) and request.method not in SAFE_METHODS:
            if obj.created_by_id != request.user.pk:
                raise PermissionDenied("You can only change notes you wrote.")

    def perform_create(self, serializer):
        serializer.save(created_by=self.request.user)
