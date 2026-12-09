from django.urls import include, path

from rest_framework_simplejwt.views import TokenRefreshView

from core.views import ChangePasswordView, LoginView, LogoutView, MeView, SetupView

urlpatterns = [
    # Auth
    path("auth/setup/", SetupView.as_view(), name="auth-setup"),
    path("auth/login/", LoginView.as_view(), name="auth-login"),
    path("auth/logout/", LogoutView.as_view(), name="auth-logout"),
    path("auth/token/refresh/", TokenRefreshView.as_view(), name="token-refresh"),
    path("auth/me/", MeView.as_view(), name="auth-me"),
    path("auth/change-password/", ChangePasswordView.as_view(), name="auth-change-password"),
    # Resources
    path("", include("core.urls")),
    path("", include("portfolio.urls")),
    path("", include("tenants.urls")),
    path("", include("reports.urls")),
    path("", include("settings_app.urls")),
    path("", include("notes.urls")),
    path("", include("attachments.urls")),
]
