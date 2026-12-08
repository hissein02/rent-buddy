"""Two roles. Admins can do everything. Standard accounts are refused by default
(core.authentication) and, where let in, filtered to their records
(core.scoping), so the only question left for a permission is "admin or not".
"""
from rest_framework.permissions import BasePermission

from .models import Role


class IsAdminRole(BasePermission):
    """Only Admin users."""

    def has_permission(self, request, view):
        return bool(
            request.user
            and request.user.is_authenticated
            and request.user.role == Role.ADMIN
        )
