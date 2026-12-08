from django.contrib.auth import get_user_model
from rest_framework import generics, status
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.throttling import ScopedRateThrottle
from rest_framework.views import APIView
from rest_framework_simplejwt.tokens import RefreshToken
from rest_framework_simplejwt.views import TokenObtainPairView

from .pagination import StandardPagination
from .permissions import IsAdminRole
from .services import delete_account
from .sessions import end_sessions
from .serializers import (
    AdminSetPasswordSerializer,
    ChangePasswordSerializer,
    UserCreateSerializer,
    UserSerializer,
    UserUpdateSerializer,
)

User = get_user_model()

# "system" is the inactive account that background jobs act as.
MANAGEABLE_USERS = User.objects.exclude(username="system").filter(deleted_at__isnull=True)


# ── Auth ────────────────────────────────────────────────────────────────

class LoginView(TokenObtainPairView):
    """JWT login — returns access + refresh tokens."""
    permission_classes = [AllowAny]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "login"


class LogoutView(APIView):
    """Blacklist the refresh token on logout."""
    owner_access = True
    permission_classes = [IsAuthenticated]

    def post(self, request):
        refresh_token = request.data.get("refresh")
        if not refresh_token:
            return Response({"detail": "refresh token required."}, status=status.HTTP_400_BAD_REQUEST)
        try:
            token = RefreshToken(refresh_token)
            token.blacklist()
        except Exception:
            pass
        return Response(status=status.HTTP_204_NO_CONTENT)


class MeView(APIView):
    """Return the current authenticated user."""
    owner_access = True
    permission_classes = [IsAuthenticated]

    def get(self, request):
        return Response(UserSerializer(request.user).data)

    def patch(self, request):
        serializer = UserSerializer(request.user, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        # Only allow updating safe fields for self
        allowed = {"first_name", "last_name", "email"}
        for field in list(serializer.validated_data.keys()):
            if field not in allowed:
                serializer.validated_data.pop(field)
        serializer.save()
        return Response(serializer.data)


class ChangePasswordView(APIView):
    """Any signed-in user changes their own password."""
    permission_classes = [IsAuthenticated]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "login"
    owner_access = True

    def post(self, request):
        serializer = ChangePasswordSerializer(data=request.data, context={"request": request})
        serializer.is_valid(raise_exception=True)
        user = request.user
        user.set_password(serializer.validated_data["new_password"])
        user.save(update_fields=["password"])
        end_sessions(user)
        # Fresh tokens, so the person changing it stays signed in here.
        refresh = RefreshToken.for_user(user)
        return Response({"access": str(refresh.access_token), "refresh": str(refresh)})


# ── User Management (admin-only) ───────────────────────────────────────

class UserListCreateView(generics.ListCreateAPIView):
    """Admin-only: list all users (paginated) / create a new user."""
    permission_classes = [IsAuthenticated, IsAdminRole]
    pagination_class = StandardPagination
    queryset = MANAGEABLE_USERS.prefetch_related("owner_records").order_by("username")

    def get_serializer_class(self):
        if self.request.method == "POST":
            return UserCreateSerializer
        return UserSerializer

    def create(self, request, *args, **kwargs):
        serializer = UserCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = serializer.save()
        return Response(UserSerializer(user).data, status=status.HTTP_201_CREATED)


class UserDetailView(APIView):
    """Admin-only: retrieve, update, or delete a single user."""
    permission_classes = [IsAuthenticated, IsAdminRole]

    def _get_user(self, pk):
        return MANAGEABLE_USERS.filter(pk=pk).first()

    def get(self, request, pk):
        user = self._get_user(pk)
        if not user:
            return Response({"detail": "Not found."}, status=status.HTTP_404_NOT_FOUND)
        return Response(UserSerializer(user).data)

    def patch(self, request, pk):
        user = self._get_user(pk)
        if not user:
            return Response({"detail": "Not found."}, status=status.HTTP_404_NOT_FOUND)

        serializer = UserUpdateSerializer(user, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)

        # Self-protection: admin cannot deactivate or demote themselves
        if user.pk == request.user.pk:
            if "is_active" in serializer.validated_data and not serializer.validated_data["is_active"]:
                return Response(
                    {"detail": "You cannot deactivate your own account."},
                    status=status.HTTP_400_BAD_REQUEST,
                )
            if "role" in serializer.validated_data and serializer.validated_data["role"] != "admin":
                return Response(
                    {"detail": "You cannot change your own role."},
                    status=status.HTTP_400_BAD_REQUEST,
                )

        serializer.save()
        return Response(UserSerializer(user).data)

    def delete(self, request, pk):
        user = self._get_user(pk)
        if not user:
            return Response({"detail": "Not found."}, status=status.HTTP_404_NOT_FOUND)

        if user.pk == request.user.pk:
            return Response(
                {"detail": "You cannot delete your own account."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        delete_account(user)
        return Response(status=status.HTTP_204_NO_CONTENT)


class UserSetPasswordView(APIView):
    """Admin-only: set a new password for any user (no old password required)."""
    permission_classes = [IsAuthenticated, IsAdminRole]

    def post(self, request, pk):
        user = MANAGEABLE_USERS.filter(pk=pk).first()
        if not user:
            return Response({"detail": "Not found."}, status=status.HTTP_404_NOT_FOUND)
        if user.pk == request.user.pk:
            return Response(
                {"detail": "Use Change password for your own account."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        serializer = AdminSetPasswordSerializer(data=request.data, context={"user": user})
        serializer.is_valid(raise_exception=True)
        user.set_password(serializer.validated_data["new_password"])
        user.save(update_fields=["password"])
        end_sessions(user)
        return Response({"detail": "Password updated successfully."})
