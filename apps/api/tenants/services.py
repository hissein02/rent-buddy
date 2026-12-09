from datetime import date, timedelta

from django.db import transaction
from django.db.models import Q

from dateutil.relativedelta import relativedelta

from audit.models import AuditAction, AuditLog

from .models import Lease, LeaseStatus


def following_period_start(lease: Lease, period_start: date) -> date:
    """First day of the period after the one starting on `period_start`."""
    following = period_start + relativedelta(months=lease.billing_interval_months)
    # A lease starting on the 29th-31st is clamped by short months; return to its
    # own day afterwards instead of staying on the 28th for good.
    if lease.start_date.day > 28 and period_start.day >= 28:
        following += relativedelta(day=lease.start_date.day)
    return following


def get_next_invoice_period_start(lease: Lease) -> date | None:
    """Start of the next period to record, or None if nothing is due yet."""
    if lease.status != LeaseStatus.ACTIVE:
        return None

    from billing.models import Invoice, InvoiceStatus

    last = (
        Invoice.objects.filter(lease=lease)
        .exclude(status=InvoiceStatus.VOID)
        .order_by("-period_start")
        .first()
    )
    candidate = last.period_end + timedelta(days=1) if last else lease.start_date

    if candidate > date.today() or (lease.end_date and candidate > lease.end_date):
        return None
    return candidate


def find_conflicting_lease(unit_id, start: date, end: date | None, exclude_pk=None) -> Lease | None:
    """Another lease on the unit whose dates overlap [start, end], if any.

    An empty end date means the lease has no end. Every status counts, so past
    and planned leases are protected as well as the current one.
    """
    others = Lease.objects.filter(unit_id=unit_id, start_date__lte=end or date.max).exclude(
        pk=exclude_pk
    )
    others = others.filter(Q(end_date__isnull=True) | Q(end_date__gte=start))
    return others.order_by("start_date").first()


def _record_missing_rent(lease: Lease, actor) -> None:
    from billing.services.invoice_service import generate_due_invoices_for_all_active_leases

    generate_due_invoices_for_all_active_leases(actor, Lease.objects.filter(pk=lease.pk))


def _mark_closed(lease: Lease, actor) -> None:
    was_terminated = AuditLog.objects.filter(
        action=AuditAction.TERMINATE_LEASE, object_type="Lease", object_id=str(lease.pk)
    ).exists()
    lease.status = LeaseStatus.TERMINATED if was_terminated else LeaseStatus.EXPIRED
    lease.save(update_fields=["status", "updated_at"])
    AuditLog.objects.create(
        actor=actor,
        action=AuditAction.UPDATE,
        object_type="Lease",
        object_id=str(lease.pk),
        object_repr=str(lease),
        reason="End date passed",
    )


def close_ended_leases(actor, leases) -> None:
    """End every active lease whose end date has passed.

    Rent still owed stays on record and keeps showing as overdue.
    """
    ended = leases.filter(status=LeaseStatus.ACTIVE, end_date__lt=date.today())
    for lease in ended:
        with transaction.atomic():
            # Record anything still missing while the lease can still be billed.
            _record_missing_rent(lease, actor)
            _mark_closed(lease, actor)


def expire_lease(lease: Lease, actor) -> Lease:
    """Mark a lease whose end date has been reached as expired."""
    if lease.status != LeaseStatus.ACTIVE:
        raise ValueError(f"Cannot expire lease in status '{lease.status}'.")
    if not lease.end_date or lease.end_date > date.today():
        raise ValueError("The lease has not reached its end date yet.")
    with transaction.atomic():
        _record_missing_rent(lease, actor)
        _mark_closed(lease, actor)
    return lease


def reopen_if_extended(lease: Lease) -> None:
    """An expired lease whose end date was moved forward becomes active again."""
    if lease.status != LeaseStatus.EXPIRED:
        return
    if lease.end_date and lease.end_date < date.today():
        return
    lease.status = LeaseStatus.ACTIVE
    lease.save(update_fields=["status", "updated_at"])


def activate_lease(lease: Lease, actor) -> Lease:
    """Transition a lease from DRAFT to ACTIVE."""
    if lease.status != LeaseStatus.DRAFT:
        raise ValueError(f"Cannot activate lease in status '{lease.status}'.")

    with transaction.atomic():
        # Lock the unit so two activations cannot both pass the check.
        type(lease.unit).objects.select_for_update().get(pk=lease.unit_id)
        if find_conflicting_lease(lease.unit_id, lease.start_date, lease.end_date, lease.pk):
            raise ValueError("Another lease on this unit covers some of these dates.")

        lease.status = LeaseStatus.ACTIVE
        lease.save(update_fields=["status", "updated_at"])

        AuditLog.objects.create(
            actor=actor,
            action=AuditAction.UPDATE,
            object_type="Lease",
            object_id=str(lease.pk),
            object_repr=str(lease),
            reason="Lease activated",
        )

    return lease


def terminate_lease(lease: Lease, reason: str, termination_date: date, actor) -> Lease:
    """Terminate an active lease."""
    if lease.status != LeaseStatus.ACTIVE:
        raise ValueError(f"Cannot terminate lease in status '{lease.status}'.")

    if termination_date < lease.start_date:
        raise ValueError("The termination date is before the lease starts.")

    from billing.models import Invoice, InvoiceStatus
    from billing.services.invoice_service import (
        generate_due_invoices_for_all_active_leases,
        void_invoice,
    )

    with transaction.atomic():
        lease.end_date = termination_date
        lease.save(update_fields=["end_date", "updated_at"])
        generate_due_invoices_for_all_active_leases(actor, Lease.objects.filter(pk=lease.pk))
        not_owed = Invoice.objects.filter(
            lease=lease, period_start__gt=termination_date, paid_amount=0
        ).exclude(status=InvoiceStatus.VOID)
        for invoice in not_owed:
            void_invoice(invoice, "Lease terminated before this period", actor)

        # A date still ahead: stays active until it passes (close_ended_leases).
        if termination_date <= date.today():
            lease.status = LeaseStatus.TERMINATED
        lease.notes = f"{lease.notes}\n[TERMINATED {termination_date}] {reason}".strip()
        lease.save(update_fields=["status", "end_date", "notes", "updated_at"])

        AuditLog.objects.create(
            actor=actor,
            action=AuditAction.TERMINATE_LEASE,
            object_type="Lease",
            object_id=str(lease.pk),
            object_repr=str(lease),
            reason=reason,
        )

    return lease


def _lease_records(lease: Lease):
    from django.db.models import Q

    from billing.models import Allocation, Invoice, Payment

    invoices = Invoice.objects.filter(lease=lease)
    payments = Payment.objects.filter(lease=lease)
    allocations = Allocation.objects.filter(
        Q(invoice__in=invoices) | Q(payment__in=payments)
    ).distinct()
    return {"invoice": invoices, "payment": payments, "allocation": allocations}


def get_lease_deletion_plan(lease: Lease) -> dict:
    """What a force delete of this lease would destroy, to show before confirming."""
    counts = {name: rows.count() for name, rows in _lease_records(lease).items()}
    return {
        "lease_id": lease.pk,
        "lease_repr": str(lease),
        "will_delete": {name: n for name, n in counts.items() if n},
        "total": sum(counts.values()),
    }


def force_delete_lease(lease: Lease, actor, reason: str = "") -> dict:
    """Delete a lease together with its rent and payment records.

    The normal delete is blocked by PROTECT on purpose. This is the escape hatch
    for test data and mistaken entries: everything is snapshotted to the audit
    log first.
    """
    from core.snapshots import to_jsonable

    plan = get_lease_deletion_plan(lease)

    with transaction.atomic():
        records = _lease_records(lease)
        snapshot = to_jsonable(
            {
                "lease": Lease.objects.filter(pk=lease.pk).values().get(),
                **{name: list(rows.values()) for name, rows in records.items()},
            }
        )
        lease_repr, lease_id = str(lease), str(lease.pk)

        # Dependency order: allocations hold both invoices and payments.
        records["allocation"].delete()
        records["invoice"].delete()
        records["payment"].delete()
        lease.delete()

        AuditLog.objects.create(
            actor=actor,
            action=AuditAction.HARD_DELETE,
            object_type="Lease",
            object_id=lease_id,
            object_repr=lease_repr,
            snapshot_json=snapshot,
            reason=reason or "Force delete (lease and all attached records)",
        )

    return plan
