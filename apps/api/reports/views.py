import csv
import io
from datetime import date, timedelta
from decimal import Decimal

from django.db.models import F, Max, Min
from django.http import HttpResponse
from django.shortcuts import get_object_or_404
from rest_framework import mixins, viewsets
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from billing.models import (
    Invoice,
    InvoiceLine,
    InvoiceLineType,
    InvoiceStatus,
    Payment,
    PaymentStatus,
)
from billing.services.arrears_service import get_portfolio_arrears_summary
from billing.services.invoice_service import generate_due_invoices_for_all_active_leases
from billing.services.rent_service import (
    delete_payment,
    get_or_create_rent_due,
    mark_paid,
    undo_payments,
    update_payment,
)
from tenants.models import Lease, LeaseStatus
from tenants.services import close_ended_leases
from core.permissions import IsAdminRole
from core.scoping import scope_invoices, scope_leases, scope_units
from portfolio.models import Unit
from .services import compute_payment_schedule
from .serializers import MarkPaidSerializer, RecordedPaymentSerializer


def _sync_rent_due(user):
    """Create any rent records that have fallen due, so the screens are current
    even if the nightly job did not run."""
    leases = scope_leases(Lease.objects.all(), user)
    generate_due_invoices_for_all_active_leases(user, leases)
    close_ended_leases(user, leases)


def _by_currency(rows):
    totals = {}
    for currency, amount in rows:
        totals[currency] = totals.get(currency, Decimal("0")) + amount
    return [{"currency": c, "amount": str(a)} for c, a in sorted(totals.items())]


def _scheduled_rent(user, year: int) -> dict:
    """{(currency, month): (due, received)} for a year, exactly as the schedule
    shows it: recorded periods plus the ones still to come."""
    today = date.today()
    totals = {}
    schedule = compute_payment_schedule(
        months_back=(today.year - year) * 12 + today.month - 1,
        months_ahead=(year + 1 - today.year) * 12 - (today.month - 1),
        user=user,
    )
    for prop in schedule["properties"]:
        for unit in prop["units"]:
            for period in unit["periods"]:
                # A period that began last year can overlap January; it belongs there.
                if period["amount"] is None or not period["month"].startswith(f"{year}-"):
                    continue
                key = (unit["currency"], int(period["month"][5:]))
                due, received = totals.get(key, (Decimal("0"), Decimal("0")))
                totals[key] = (
                    due + Decimal(period["amount"]),
                    received + Decimal(period["paid"] or "0"),
                )
    return totals


def _scheduled_years(rent, user, current: int) -> tuple[int, int]:
    """First and last year that have anything to show."""
    span = rent.aggregate(first=Min("due_date"), last=Max("due_date"))
    first = min(span["first"].year, current) if span["first"] else current
    last = max(span["last"].year, current) if span["last"] else current
    for lease in scope_leases(Lease.objects.filter(status=LeaseStatus.ACTIVE), user):
        ahead = lease.end_date.year if lease.end_date else current + 1
        last = max(last, min(ahead, current + 1), lease.start_date.year)
    return first, last


def _rent_records(user):
    return scope_invoices(
        Invoice.objects.exclude(status=InvoiceStatus.VOID)
        .filter(pk__in=InvoiceLine.objects.filter(
            line_type=InvoiceLineType.RENT).values("invoice_id")),
        user,
    ).select_related("lease__tenant", "lease__unit__building")


class YearlyRentView(APIView):
    """Rent due in one calendar year, month by month, and how much of it came in."""
    permission_classes = [IsAuthenticated]
    owner_access = True

    def get(self, request):
        current = date.today().year
        _sync_rent_due(request.user)
        first, last = _scheduled_years(_rent_records(request.user), request.user, current)
        try:
            year = int(request.query_params.get("year") or current)
        except ValueError:
            raise ValueError("The year must be a number.") from None
        year = min(max(year, first), last)

        totals = _scheduled_rent(request.user, year)

        series = []
        for currency in sorted({currency for currency, _month in totals}) or ["XAF"]:
            months = [totals.get((currency, m), (Decimal("0"), Decimal("0"))) for m in range(1, 13)]
            series.append({
                "currency": currency,
                "expected": str(sum(e for e, _c in months)),
                "collected": str(sum(c for _e, c in months)),
                "months": [
                    {"month": f"{year}-{n:02d}", "expected": str(e), "collected": str(c)}
                    for n, (e, c) in enumerate(months, start=1)
                ],
            })
        return Response({"year": year, "first_year": first, "last_year": last, "series": series})


class DashboardKPIView(APIView):
    """Collected this month, what is overdue, and occupancy."""
    permission_classes = [IsAuthenticated]
    owner_access = True

    def get(self, request):
        user = request.user
        _sync_rent_due(user)
        today = date.today()

        rent = _rent_records(user)

        this_month = [
            (currency, due, received)
            for (currency, month), (due, received) in _scheduled_rent(user, today.year).items()
            if month == today.month
        ]
        overdue = list(
            rent.filter(due_date__lt=today, paid_amount__lt=F("total_amount"))
            .order_by("due_date")
        )

        units = scope_units(Unit.objects.filter(is_active=True), user)
        total_units = units.count()
        occupied = units.filter(leases__status=LeaseStatus.ACTIVE).distinct().count()

        expiring = scope_leases(
            Lease.objects.filter(
                status=LeaseStatus.ACTIVE,
                end_date__lte=today + timedelta(days=60),
            ),
            user,
        ).select_related("tenant", "unit__building").order_by("end_date")

        return Response({
            "collected_this_month": _by_currency((c, received) for c, _due, received in this_month),
            "expected_this_month": _by_currency((c, due) for c, due, _received in this_month),
            "overdue_total": _by_currency((i.currency, i.balance) for i in overdue),
            "total_units": total_units,
            "occupied_units": occupied,
            "overdue": [
                {
                    "invoice_id": i.pk,
                    "lease_id": i.lease_id,
                    "tenant": i.lease.tenant.display_name,
                    "unit": i.lease.unit.name,
                    "property": i.lease.unit.building.name,
                    "due_date": str(i.due_date),
                    "balance": str(i.balance),
                    "amount": str(i.total_amount),
                    "paid": str(i.paid_amount),
                    "currency": i.currency,
                }
                for i in overdue
            ],
            "ending_soon": [
                {
                    "lease_id": lease.pk,
                    "tenant": lease.tenant.display_name,
                    "unit": lease.unit.name,
                    "property": lease.unit.building.name,
                    "end_date": str(lease.end_date),
                }
                for lease in expiring
            ],
        })


class MarkPaidView(APIView):
    """Record rent received, by rent record or by lease + period start."""
    permission_classes = [IsAuthenticated]
    owner_access = True

    def post(self, request):
        serializer = MarkPaidSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data
        if data.get("invoice_id"):
            invoice = get_object_or_404(
                scope_invoices(Invoice.objects.all(), request.user), pk=data["invoice_id"]
            )
        else:
            lease = get_object_or_404(
                scope_leases(Lease.objects.all(), request.user), pk=data["lease_id"]
            )
            invoice = get_or_create_rent_due(lease, data["period_start"], request.user)
        mark_paid(
            invoice, request.user,
            payment_date=data.get("payment_date") or date.today(),
            payment_method=data["payment_method"],
            amount=data.get("amount"),
        )
        return Response({"invoice_id": invoice.pk})


class UndoPaymentView(APIView):
    permission_classes = [IsAuthenticated]
    owner_access = True

    def post(self, request):
        invoice = get_object_or_404(
            scope_invoices(Invoice.objects.all(), request.user),
            pk=request.data.get("invoice_id") or 0,
        )
        undo_payments(invoice, request.user)
        return Response({"invoice_id": invoice.pk})


class ArrearsReportView(APIView):
    """Detailed arrears report."""
    permission_classes = [IsAuthenticated, IsAdminRole]

    def get(self, request):
        summary = get_portfolio_arrears_summary()
        summary["total_overdue_amount"] = str(summary["total_overdue_amount"])
        summary["as_of_date"] = str(summary["as_of_date"])

        today = date.today()
        overdue_invoices = (
            Invoice.objects.filter(due_date__lt=today)
            .exclude(status__in=[InvoiceStatus.PAID, InvoiceStatus.VOID])
            .select_related("lease__tenant", "lease__unit__building")
            .order_by("due_date")
        )

        items = []
        for inv in overdue_invoices:
            items.append({
                "invoice_number": inv.invoice_number,
                "tenant": inv.lease.tenant.display_name,
                "unit": str(inv.lease.unit),
                "due_date": str(inv.due_date),
                "days_overdue": (today - inv.due_date).days,
                "total_amount": str(inv.total_amount),
                "paid_amount": str(inv.paid_amount),
                "balance": str(inv.balance),
                "currency": inv.currency,
            })

        return Response({**summary, "items": items})


# ── Exports ──────────────────────────────────────────────────
EXPORT_ROW_CAP = 10000


def _csv_response(headers, rows, filename):
    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(headers)
    writer.writerows(rows)
    # BOM so Excel opens accented text correctly instead of mojibake.
    response = HttpResponse("\ufeff" + output.getvalue(), content_type="text/csv; charset=utf-8")
    response["Content-Disposition"] = f'attachment; filename="{filename}.csv"'
    return response


def _xlsx_response(headers, rows, filename, sheet_title):
    from openpyxl import Workbook
    from openpyxl.styles import Alignment, Font, PatternFill
    from openpyxl.utils import get_column_letter

    wb = Workbook()
    ws = wb.active
    ws.title = sheet_title
    ws.append(headers)

    head_font = Font(bold=True, color="FFFFFF")
    head_fill = PatternFill("solid", fgColor="2D5A73")   # brand primary-600
    for cell in ws[1]:
        cell.font = head_font
        cell.fill = head_fill
        cell.alignment = Alignment(vertical="center")

    for row in rows:
        ws.append(row)

    for i, header in enumerate(headers, start=1):
        longest = max([len(str(header))] + [len(str(r[i - 1])) for r in rows] or [0])
        ws.column_dimensions[get_column_letter(i)].width = min(max(longest + 2, 10), 42)

    ws.freeze_panes = "A2"          # headers stay visible while scrolling
    ws.auto_filter.ref = ws.dimensions

    buffer = io.BytesIO()
    wb.save(buffer)
    response = HttpResponse(
        buffer.getvalue(),
        content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    )
    response["Content-Disposition"] = f'attachment; filename="{filename}.xlsx"'
    return response


def _export(request, headers, rows, filename, sheet_title):
    """Serve the same rows as CSV or XLSX, chosen with ?fmt=."""
    if request.query_params.get("fmt", "csv").lower() in ("xlsx", "excel"):
        return _xlsx_response(headers, rows, filename, sheet_title)
    return _csv_response(headers, rows, filename)


class InvoicesCsvExportView(APIView):
    """Export invoices as CSV or Excel."""
    permission_classes = [IsAuthenticated, IsAdminRole]

    def get(self, request):
        invoices = (
            Invoice.objects.select_related("lease__tenant", "lease__unit__building")
            .exclude(status=InvoiceStatus.VOID)
            .order_by("-due_date")[:EXPORT_ROW_CAP]
        )
        headers = [
            "Invoice Number", "Tenant", "Unit", "Property",
            "Invoice Date", "Period Start", "Period End", "Due Date",
            "Total Amount", "Paid Amount", "Balance", "Status", "Currency",
        ]
        rows = [
            [
                inv.invoice_number,
                inv.lease.tenant.display_name,
                inv.lease.unit.name,
                inv.lease.unit.building.name,
                inv.invoice_date or inv.created_at.date(),
                inv.period_start,
                inv.period_end,
                inv.due_date,
                inv.total_amount,
                inv.paid_amount,
                inv.balance,
                inv.status,
                inv.currency,
            ]
            for inv in invoices
        ]
        return _export(request, headers, rows, "invoices", "Factures")


class PaymentScheduleView(APIView):
    """Rent-roll style payment schedule across all active leases."""
    permission_classes = [IsAuthenticated]
    owner_access = True

    def get(self, request):
        months_ahead = int(request.query_params.get("months", 6))
        months_back = int(request.query_params.get("months_back", 3))
        property_id = request.query_params.get("property")
        property_id = int(property_id) if property_id else None

        _sync_rent_due(request.user)
        schedule = compute_payment_schedule(
            months_back=months_back,
            months_ahead=months_ahead,
            property_id=property_id,
            user=request.user,
        )
        return Response(schedule)


class PaymentsCsvExportView(APIView):
    """Export payments as CSV or Excel."""
    permission_classes = [IsAuthenticated, IsAdminRole]

    def get(self, request):
        payments = (
            Payment.objects.select_related("lease__tenant", "lease__unit")
            .exclude(status=PaymentStatus.VOID)
            .order_by("-payment_date")[:EXPORT_ROW_CAP]
        )
        headers = [
            "ID", "Tenant", "Unit", "Amount", "Currency",
            "Payment Date", "Method", "Reference", "Notes",
        ]
        rows = [
            [
                p.pk,
                p.lease.tenant.display_name,
                p.lease.unit.name,
                p.amount,
                p.currency,
                p.payment_date,
                p.payment_method,
                p.reference,
                p.notes,
            ]
            for p in payments
        ]
        return _export(request, headers, rows, "payments", "Paiements")


class RecordedPaymentViewSet(
    mixins.ListModelMixin,
    mixins.RetrieveModelMixin,
    mixins.UpdateModelMixin,
    mixins.DestroyModelMixin,
    viewsets.GenericViewSet,
):
    """Look through, correct and remove recorded payments.

    Payments are only ever created from the schedule (MarkPaidView).
    """
    serializer_class = RecordedPaymentSerializer
    permission_classes = [IsAuthenticated]
    owner_access = True
    search_fields = [
        "lease__tenant__first_name", "lease__tenant__last_name", "lease__tenant__company_name",
        "lease__unit__name", "lease__unit__building__name",
    ]
    ordering_fields = ["payment_date", "amount", "created_at"]
    ordering = ["-payment_date", "-created_at"]

    def get_queryset(self):
        payments = (
            Payment.objects.filter(status=PaymentStatus.POSTED)
            .select_related("lease__tenant", "lease__unit__building", "created_by")
            .prefetch_related("allocations__invoice")
        )
        return scope_invoices(payments, self.request.user)

    def perform_update(self, serializer):
        update_payment(serializer.instance, serializer.validated_data, self.request.user)
        serializer.instance = self.get_queryset().get(pk=serializer.instance.pk)

    def perform_destroy(self, instance):
        delete_payment(instance, self.request.user)
