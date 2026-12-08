from django.urls import path

from rest_framework.routers import DefaultRouter

from .views import (
    DashboardKPIView,
    MarkPaidView,
    PaymentScheduleView,
    RecordedPaymentViewSet,
    UndoPaymentView,
    YearlyRentView,
)

router = DefaultRouter()
router.register("reports/payments", RecordedPaymentViewSet, basename="recorded-payment")

urlpatterns = [
    path("reports/dashboard/", DashboardKPIView.as_view(), name="report-dashboard"),
    path("reports/yearly/", YearlyRentView.as_view(), name="report-yearly"),
    path(
        "reports/payment-schedule/", PaymentScheduleView.as_view(), name="report-payment-schedule"
    ),
    path("reports/payment-schedule/mark-paid/", MarkPaidView.as_view(), name="rent-mark-paid"),
    path("reports/payment-schedule/undo/", UndoPaymentView.as_view(), name="rent-undo"),
] + router.urls
