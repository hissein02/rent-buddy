from rest_framework.exceptions import PermissionDenied

from rest_framework_simplejwt.authentication import JWTAuthentication

from .scoping import is_standard


class ScopedJWTAuthentication(JWTAuthentication):
    """Standard accounts are refused by default.

    A view must set `standard_access = True` to let them in, which it should only do
    once its data is filtered to the owner's records.
    """

    def authenticate(self, request):
        result = super().authenticate(request)
        if result and is_standard(result[0]):
            view = request.parser_context.get("view")
            if not getattr(view, "standard_access", False):
                raise PermissionDenied("Your account cannot access this.")
        return result
