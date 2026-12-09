"""The payment schedule: recorded rent plus the periods still to come, by property."""

from datetime import date, timedelta
from decimal import Decimal

from django.db.models import Q

from dateutil.relativedelta import relativedelta

from billing.models import Allocation, Invoice, InvoiceStatus
from core.scoping import scope_leases
from tenants.models import Lease, LeaseStatus
from tenants.services import following_period_start


def _iter_billing_periods(lease: Lease, window_start: date, window_end: date):
    """Yield (period_start, period_end) for a lease within a date window."""
    cursor = lease.start_date
    lease_end = lease.end_date or (window_end + relativedelta(months=6))

    while cursor <= window_end and cursor <= lease_end:
        period_end = following_period_start(lease, cursor) - timedelta(days=1)
        if lease.end_date and period_end > lease.end_date:
            period_end = lease.end_date

        if period_end >= window_start:
            yield cursor, period_end

        cursor = period_end + timedelta(days=1)


def _get_month_key(dt: date) -> str:
    return dt.strftime("%Y-%m")


def _period_status(invoice, today: date) -> str:
    if invoice.status == InvoiceStatus.PAID:
        return "paid"
    if invoice.status == InvoiceStatus.PARTIALLY_PAID:
        return "partially_paid"
    if invoice.due_date < today and invoice.balance > 0:
        return "overdue"
    return "issued"


def compute_payment_schedule(
    months_back: int = 3,
    months_ahead: int = 6,
    property_id: int | None = None,
    owner_id: int | None = None,
    unit_ids: list[int] | None = None,
    user=None,
) -> dict:
    """Months, and for each property its let units with one entry per month."""
    today = date.today()
    window_start = today.replace(day=1) - relativedelta(months=months_back)
    window_end = today.replace(day=1) + relativedelta(months=months_ahead) - timedelta(days=1)

    months = []
    cursor = window_start
    while cursor <= window_end:
        months.append(_get_month_key(cursor))
        cursor += relativedelta(months=1)

    # Active leases, plus ended ones that have rent recorded in the window.
    recorded = Invoice.objects.exclude(status=InvoiceStatus.VOID)
    ended_with_rent = recorded.filter(period_start__range=(window_start, window_end))
    leases = Lease.objects.filter(
        Q(status=LeaseStatus.ACTIVE)
        | Q(
            status__in=[LeaseStatus.EXPIRED, LeaseStatus.TERMINATED],
            pk__in=ended_with_rent.values("lease_id"),
        )
    ).select_related("unit__building", "tenant")
    leases = scope_leases(leases, user)
    if property_id:
        leases = leases.filter(unit__building_id=property_id)
    if owner_id:
        leases = leases.filter(unit__building__owner_id=owner_id)
    if unit_ids is not None:
        leases = leases.filter(unit_id__in=unit_ids)

    by_month = {
        (invoice.lease_id, _get_month_key(invoice.period_start)): invoice
        for invoice in recorded.filter(lease__in=leases)
    }

    # Rent periods whose payments have files, for the paperclip.
    with_files = set(
        Allocation.objects.filter(
            invoice__in=[i.pk for i in by_month.values()], payment__attachments__isnull=False
        ).values_list("invoice_id", flat=True)
    )

    properties: dict[int, dict] = {}
    for lease in leases:
        building = lease.unit.building
        entry = properties.setdefault(
            building.id, {"id": building.id, "name": building.name, "units": {}}
        )
        unit = entry["units"].setdefault(
            lease.unit_id, {"unit_id": lease.unit_id, "unit_name": lease.unit.name, "periods": []}
        )

        seen = set()
        for period_start, period_end in _iter_billing_periods(lease, window_start, window_end):
            month = _get_month_key(period_start)
            if month in seen:
                continue
            invoice = by_month.get((lease.id, month))
            if invoice:
                period_start, period_end = invoice.period_start, invoice.period_end
                status = _period_status(invoice, today)
                amount, paid = invoice.total_amount, str(invoice.paid_amount)
            elif lease.status != LeaseStatus.ACTIVE:
                continue  # an ended lease only shows what was actually recorded
            else:
                status = "overdue" if period_start < today else "future"
                amount, paid = lease.rent_period_total, None
            seen.add(month)
            # Several leases of one unit can share a month: each gets its own entry.
            unit["periods"].append(
                {
                    "month": month,
                    "status": status,
                    "amount": str(Decimal(amount)),
                    "paid": paid,
                    "invoice_id": invoice.id if invoice else None,
                    "has_files": bool(invoice and invoice.id in with_files),
                    "period_start": period_start.isoformat(),
                    "period_end": period_end.isoformat(),
                    "lease_id": lease.id,
                    "tenant_name": lease.tenant.display_name,
                    "currency": lease.currency,
                }
            )

    ordered = sorted(properties.values(), key=lambda p: p["name"])
    for entry in ordered:
        entry["units"] = sorted(entry["units"].values(), key=lambda u: u["unit_name"])
        for unit in entry["units"]:
            unit["periods"].sort(key=lambda p: (p["month"], p["period_start"]))

    return {"months": months, "properties": ordered}
