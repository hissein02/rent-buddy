from rest_framework.exceptions import PermissionDenied
from rest_framework_simplejwt.authentication import JWTAuthentication

from .scoping import is_owner


class OwnerAwareJWTAuthentication(JWTAuthentication):
    """Owner accounts are refused by default.

    A view must set `owner_access = True` to let them in, which it should only do
    once its data is filtered to the owner's records.
    """

    def authenticate(self, request):
        result = super().authenticate(request)
        if result and is_owner(result[0]):
            view = request.parser_context.get("view")
            if not getattr(view, "owner_access", False):
                raise PermissionDenied("Owner accounts cannot access this.")
        return result
