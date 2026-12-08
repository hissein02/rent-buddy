from django.urls import path

from .views import (
    DashboardKPIView,
    MarkPaidView,
    UndoPaymentView,
    ArrearsReportView,
    PaymentScheduleView,
    InvoicesCsvExportView,
    PaymentsCsvExportView,
)

urlpatterns = [
    path("reports/dashboard/", DashboardKPIView.as_view(), name="report-dashboard"),
    path("reports/arrears/", ArrearsReportView.as_view(), name="report-arrears"),
    path("reports/payment-schedule/", PaymentScheduleView.as_view(), name="report-payment-schedule"),
    path("reports/payment-schedule/mark-paid/", MarkPaidView.as_view(), name="rent-mark-paid"),
    path("reports/payment-schedule/undo/", UndoPaymentView.as_view(), name="rent-undo"),
    path("reports/export/invoices/", InvoicesCsvExportView.as_view(), name="export-invoices"),
    path("reports/export/payments/", PaymentsCsvExportView.as_view(), name="export-payments"),
]
