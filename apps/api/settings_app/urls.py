from django.urls import path

from .views import BrandingView, CompanyInfoView, CompanyLogoView

urlpatterns = [
    path("branding/", BrandingView.as_view(), name="public-branding"),
    path("settings/company/", CompanyInfoView.as_view(), name="settings-company"),
    path("settings/company/logo/", CompanyLogoView.as_view(), name="settings-company-logo"),
]
