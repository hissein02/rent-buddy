from datetime import date, timedelta
from decimal import Decimal

from django.db.models import F, Max, Min
from django.shortcuts import get_object_or_404

from rest_framework import mixins, viewsets
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from attachments.flags import annotate_files
from billing.models import Invoice, InvoiceStatus, Payment, PaymentStatus
from billing.services.invoice_service import generate_due_invoices_for_all_active_leases
from billing.services.rent_service import (
    delete_payment,
    get_or_create_rent_due,
    mark_paid,
    undo_payments,
    update_payment,
)
from core.scoping import scope_invoices, scope_leases, scope_units
from portfolio.models import Unit
from tenants.models import Lease, LeaseStatus
from tenants.services import close_ended_leases

from .serializers import MarkPaidSerializer, RecordedPaymentSerializer
from .services import compute_payment_schedule


def _sync_rent_due(user):
    """Create any rent records that have fallen due, so the screens are current
    even if the nightly job did not run."""
    leases = scope_leases(Lease.objects.all(), user)
    generate_due_invoices_for_all_active_leases(user, leases)
    close_ended_leases(user, leases)


def _unit_filter(request) -> list[int] | None:
    """The units the overview is limited to, or None for all of them.

    `units` is a comma-separated list of ids. Given but empty, it means none.
    """
    if "units" not in request.query_params:
        return None
    try:
        return [int(part) for part in request.query_params["units"].split(",") if part.strip()]
    except ValueError:
        raise ValueError("The units must be a list of numbers.") from None


def _in_units(queryset, unit_ids, path: str):
    return queryset if unit_ids is None else queryset.filter(**{f"{path}__in": unit_ids})


def _by_currency(rows):
    totals = {}
    for currency, amount in rows:
        totals[currency] = totals.get(currency, Decimal("0")) + amount
    return [{"currency": c, "amount": str(a)} for c, a in sorted(totals.items())]


def _scheduled_rent(user, year: int, unit_ids=None) -> dict:
    """{(currency, month): (due, received)} for a year, exactly as the schedule
    shows it: recorded periods plus the ones still to come."""
    today = date.today()
    totals = {}
    schedule = compute_payment_schedule(
        months_back=(today.year - year) * 12 + today.month - 1,
        months_ahead=(year + 1 - today.year) * 12 - (today.month - 1),
        unit_ids=unit_ids,
        user=user,
    )
    for prop in schedule["properties"]:
        for unit in prop["units"]:
            for period in unit["periods"]:
                # A period that began last year can overlap January; it belongs there.
                if not period["month"].startswith(f"{year}-"):
                    continue
                key = (period["currency"], int(period["month"][5:]))
                due, received = totals.get(key, (Decimal("0"), Decimal("0")))
                totals[key] = (
                    due + Decimal(period["amount"]),
                    received + Decimal(period["paid"] or "0"),
                )
    return totals


def _scheduled_years(rent, user, current: int, unit_ids=None) -> tuple[int, int]:
    """First and last year that have anything to show."""
    span = rent.aggregate(first=Min("due_date"), last=Max("due_date"))
    first = min(span["first"].year, current) if span["first"] else current
    last = max(span["last"].year, current) if span["last"] else current
    active = _in_units(Lease.objects.filter(status=LeaseStatus.ACTIVE), unit_ids, "unit")
    for lease in scope_leases(active, user):
        ahead = lease.end_date.year if lease.end_date else current + 1
        last = max(last, min(ahead, current + 1), lease.start_date.year)
    return first, last


def _rent_records(user, unit_ids=None):
    records = scope_invoices(Invoice.objects.exclude(status=InvoiceStatus.VOID), user)
    return _in_units(records, unit_ids, "lease__unit").select_related(
        "lease__tenant", "lease__unit__building"
    )


class YearlyRentView(APIView):
    """Rent due in one calendar year, month by month, and how much of it came in."""

    permission_classes = [IsAuthenticated]
    standard_access = True

    def get(self, request):
        current = date.today().year
        _sync_rent_due(request.user)
        unit_ids = _unit_filter(request)
        first, last = _scheduled_years(
            _rent_records(request.user, unit_ids), request.user, current, unit_ids
        )
        try:
            year = int(request.query_params.get("year") or current)
        except ValueError:
            raise ValueError("The year must be a number.") from None
        year = min(max(year, first), last)

        totals = _scheduled_rent(request.user, year, unit_ids)

        series = []
        for currency in sorted({currency for currency, _month in totals}) or [
            request.user.default_currency
        ]:
            months = [totals.get((currency, m), (Decimal("0"), Decimal("0"))) for m in range(1, 13)]
            series.append(
                {
                    "currency": currency,
                    "expected": str(sum(e for e, _c in months)),
                    "collected": str(sum(c for _e, c in months)),
                    "months": [
                        {"month": f"{year}-{n:02d}", "expected": str(e), "collected": str(c)}
                        for n, (e, c) in enumerate(months, start=1)
                    ],
                }
            )
        return Response({"year": year, "first_year": first, "last_year": last, "series": series})


class DashboardKPIView(APIView):
    """Collected this month, what is overdue, and occupancy."""

    permission_classes = [IsAuthenticated]
    standard_access = True

    def get(self, request):
        user = request.user
        _sync_rent_due(user)
        today = date.today()
        unit_ids = _unit_filter(request)

        rent = _rent_records(user, unit_ids)

        this_month = [
            (currency, due, received)
            for (currency, month), (due, received) in _scheduled_rent(
                user, today.year, unit_ids
            ).items()
            if month == today.month
        ]
        overdue = list(
            rent.filter(due_date__lt=today, paid_amount__lt=F("total_amount")).order_by("due_date")
        )

        units = scope_units(_in_units(Unit.objects.filter(is_active=True), unit_ids, "pk"), user)
        total_units = units.count()
        occupied = (
            units.filter(leases__status=LeaseStatus.ACTIVE, leases__start_date__lte=today)
            .distinct()
            .count()
        )

        expiring = (
            scope_leases(
                _in_units(
                    Lease.objects.filter(
                        status=LeaseStatus.ACTIVE,
                        end_date__lte=today + timedelta(days=60),
                    ),
                    unit_ids,
                    "unit",
                ),
                user,
            )
            .select_related("tenant", "unit__building")
            .order_by("end_date")
        )

        return Response(
            {
                "collected_this_month": _by_currency(
                    (c, received) for c, _due, received in this_month
                ),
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
                        "period_start": str(i.period_start),
                        "period_end": str(i.period_end),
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
            }
        )


class MarkPaidView(APIView):
    """Record rent received, by rent record or by lease + period start."""

    permission_classes = [IsAuthenticated]
    standard_access = True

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
            invoice,
            request.user,
            payment_date=data.get("payment_date") or date.today(),
            payment_method=data["payment_method"],
            amount=data.get("amount"),
            notes=data["notes"],
        )
        return Response({"invoice_id": invoice.pk})


class UndoPaymentView(APIView):
    permission_classes = [IsAuthenticated]
    standard_access = True

    def post(self, request):
        invoice = get_object_or_404(
            scope_invoices(Invoice.objects.all(), request.user),
            pk=request.data.get("invoice_id") or 0,
        )
        undo_payments(invoice, request.user)
        return Response({"invoice_id": invoice.pk})


class PaymentScheduleView(APIView):
    """Rent-roll style payment schedule across all active leases."""

    permission_classes = [IsAuthenticated]
    standard_access = True

    def get(self, request):
        months_ahead = int(request.query_params.get("months", 6))
        months_back = int(request.query_params.get("months_back", 3))
        property_id = request.query_params.get("property")
        property_id = int(property_id) if property_id else None
        owner_id = request.query_params.get("owner")
        owner_id = int(owner_id) if owner_id else None

        _sync_rent_due(request.user)
        schedule = compute_payment_schedule(
            months_back=months_back,
            months_ahead=months_ahead,
            property_id=property_id,
            owner_id=owner_id,
            user=request.user,
        )
        return Response(schedule)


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
    standard_access = True
    search_fields = [
        "lease__tenant__first_name",
        "lease__tenant__last_name",
        "lease__tenant__company_name",
        "lease__unit__name",
        "lease__unit__building__name",
    ]
    ordering_fields = ["payment_date", "amount", "created_at"]
    ordering = ["-payment_date", "-created_at"]

    def get_queryset(self):
        payments = (
            Payment.objects.filter(status=PaymentStatus.POSTED)
            .select_related("lease__tenant", "lease__unit__building", "created_by")
            .prefetch_related("allocations__invoice")
        )
        return scope_invoices(annotate_files(payments, "payment"), self.request.user)

    def perform_update(self, serializer):
        update_payment(serializer.instance, serializer.validated_data, self.request.user)
        serializer.instance = self.get_queryset().get(pk=serializer.instance.pk)

    def perform_destroy(self, instance):
        delete_payment(instance, self.request.user)
