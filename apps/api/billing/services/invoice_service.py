"""Creating and cancelling the rent due for each period of a lease."""
import logging
from datetime import date, timedelta
from decimal import ROUND_HALF_UP, Decimal
from typing import Optional

from django.db import transaction
from django.utils import timezone

from audit.models import AuditAction, AuditLog
from billing.models import Invoice, InvoiceStatus
from tenants.models import Lease, LeaseStatus
from tenants.services import following_period_start, get_next_invoice_period_start

logger = logging.getLogger(__name__)

# Upper bound on how many periods one lease may be caught up by in a single run.
MAX_CATCH_UP_PERIODS = 120


def _money_step(reference: Decimal) -> Decimal:
    """Round to whole units for zero-decimal currencies (XAF), cents otherwise."""
    return Decimal("1") if reference % 1 == 0 else Decimal("0.01")


@transaction.atomic
def generate_invoice(lease: Lease, period_start: date, actor) -> Optional[Invoice]:
    """The rent due for the period starting on `period_start`, created once.

    Returns the existing record if there is one, and None for an inactive lease.
    """
    if lease.status != LeaseStatus.ACTIVE:
        return None

    # Serialise generation per lease, until the transaction ends.
    Lease.objects.select_for_update().get(pk=lease.pk)
    existing = (
        Invoice.objects.filter(
            lease=lease,
            period_start__year=period_start.year,
            period_start__month=period_start.month,
        )
        .exclude(status=InvoiceStatus.VOID)
        .first()
    )
    if existing:
        return existing

    full_end = following_period_start(lease, period_start) - timedelta(days=1)
    period_end = full_end
    amount = lease.rent_period_total
    # A lease ending mid-period owes only the days it actually covers.
    if lease.end_date and period_end > lease.end_date:
        period_end = lease.end_date
        full_days = (full_end - period_start).days + 1
        billed_days = (period_end - period_start).days + 1
        amount = (amount / Decimal(full_days) * Decimal(billed_days)).quantize(
            _money_step(amount), rounding=ROUND_HALF_UP
        )

    invoice = Invoice.objects.create(
        lease=lease,
        period_start=period_start,
        period_end=period_end,
        due_date=period_start,
        currency=lease.currency,
        total_amount=amount,
        created_by=actor,
    )
    AuditLog.objects.create(
        actor=actor,
        action=AuditAction.CREATE,
        object_type="Invoice",
        object_id=str(invoice.pk),
        object_repr=str(invoice),
    )
    return invoice


def void_invoice(invoice: Invoice, reason: str, actor) -> Invoice:
    """Cancel a period nothing has been paid towards."""
    if invoice.status == InvoiceStatus.VOID:
        raise ValueError("This rent period is already cancelled.")
    if invoice.paid_amount > 0:
        raise ValueError("Undo the payments before cancelling this rent period.")

    with transaction.atomic():
        invoice.status = InvoiceStatus.VOID
        invoice.void_reason = reason
        invoice.voided_by = actor
        invoice.voided_at = timezone.now()
        invoice.save(update_fields=["status", "void_reason", "voided_by", "voided_at", "updated_at"])
        AuditLog.objects.create(
            actor=actor,
            action=AuditAction.VOID,
            object_type="Invoice",
            object_id=str(invoice.pk),
            object_repr=str(invoice),
            reason=reason,
        )
    return invoice


def generate_due_invoices_for_all_active_leases(actor, leases=None) -> list:
    """Record every period that has fallen due and is not recorded yet.

    Runs when the schedule or overview is opened. A lease several periods behind
    is brought fully up to date at once.
    """
    today = date.today()
    generated = []
    leases = Lease.objects.all() if leases is None else leases

    for lease in leases.filter(status=LeaseStatus.ACTIVE).select_related("unit", "tenant"):
        try:
            for _ in range(MAX_CATCH_UP_PERIODS):
                start = get_next_invoice_period_start(lease)
                if not start or start > today:
                    break
                invoice = generate_invoice(lease, start, actor)
                if invoice is None:
                    break
                generated.append(invoice)
            else:
                logger.warning("Lease %s hit the catch-up cap; check its start date.", lease.pk)
        except Exception:
            logger.exception("Failed to record rent for lease %s", lease.pk)

    return generated
