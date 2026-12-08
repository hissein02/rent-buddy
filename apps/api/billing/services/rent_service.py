"""One-click rent tracking. Invoices stay behind the scenes as "rent due" records."""
from datetime import date
from decimal import Decimal

from django.db import transaction

from audit.models import AuditAction, AuditLog
from billing.models import Invoice, InvoiceStatus, Payment, PaymentStatus
from core.models import format_number
from billing.services.allocation_service import (
    _recalculate_invoice_status,
    allocate,
    remove_allocation,
)
from billing.services.invoice_service import generate_invoice, generate_stub_invoice
from billing.services.payment_service import hard_delete_payment, post_payment, void_payment
from tenants.models import Lease


def get_or_create_rent_due(lease: Lease, period_start: date, actor) -> Invoice:
    """The rent record for one period of the lease, creating it if needed.

    Earlier periods are created too: catch-up generation continues from the
    latest record, so paying a month in advance must not leave a hole behind it.
    """
    from reports.services import _iter_billing_periods

    periods = list(_iter_billing_periods(lease, lease.start_date.replace(day=1), period_start))
    if period_start not in [start for start, _end, _stub in periods]:
        raise ValueError("That date is not the start of a rent period for this lease.")

    with transaction.atomic():
        for start, _end, is_stub in periods:
            invoice = generate_stub_invoice(lease, actor) if is_stub else None
            invoice = invoice or generate_invoice(lease, start, actor)
            if invoice is None:
                raise ValueError("Only active leases can have new rent periods.")
            if start == period_start:
                return invoice


def mark_paid(invoice: Invoice, actor, payment_date: date, payment_method: str,
              amount: Decimal | None = None):
    """Record money received for a rent period (the whole balance by default)."""
    with transaction.atomic():
        invoice = Invoice.objects.select_for_update().get(pk=invoice.pk)
        if invoice.status == InvoiceStatus.VOID:
            raise ValueError("This rent period was cancelled.")
        if invoice.balance <= 0:
            raise ValueError("This rent period is already paid.")
        amount = invoice.balance if amount is None else amount
        if amount > invoice.balance:
            raise ValueError("The amount is more than what is left to pay.")
        payment = post_payment(
            lease=invoice.lease, amount=amount, currency=invoice.currency,
            payment_date=payment_date, payment_method=payment_method,
            reference="", notes="", actor=actor,
        )
        allocate(payment, invoice, amount, actor)
    return payment


def undo_payments(invoice: Invoice, actor) -> None:
    """Take back every payment recorded against a rent period."""
    reason = "Undone from the payment schedule"
    with transaction.atomic():
        allocations = list(
            invoice.allocations.select_related("payment").exclude(
                payment__status=PaymentStatus.VOID
            )
        )
        if not allocations:
            raise ValueError("There is no payment to undo.")
        for allocation in allocations:
            # Re-read: each step changes the invoice's paid amount.
            allocation.invoice.refresh_from_db()
            if allocation.payment.allocations.exclude(invoice=invoice).exists():
                remove_allocation(allocation, reason, actor)
            else:
                void_payment(allocation.payment, reason, actor)


EDITABLE_FIELDS = ("payment_date", "payment_method", "notes")


def amount_ceiling(payment: Payment) -> Decimal | None:
    """The most this payment can be: what the month still owes without it.

    None when the amount cannot be edited, because the money is spread over
    several periods or over none.
    """
    allocations = list(payment.allocations.all())
    if len(allocations) != 1 or allocations[0].amount != payment.amount:
        return None
    return allocations[0].invoice.balance + payment.amount


def update_payment(payment: Payment, changes: dict, actor) -> Payment:
    """Correct a recorded payment and keep the month it pays in step."""
    with transaction.atomic():
        payment = Payment.objects.select_for_update().get(pk=payment.pk)
        before = {
            "amount": str(payment.amount),
            **{name: str(getattr(payment, name)) for name in EDITABLE_FIELDS},
        }
        amount = changes.get("amount")
        if amount is not None and amount != payment.amount:
            ceiling = amount_ceiling(payment)
            if ceiling is None:
                raise ValueError("This payment covers several periods; delete it and record it again.")
            if amount > ceiling:
                limit = format_number(ceiling, actor.number_format)
                raise ValueError(f"The amount cannot be more than {limit} for that period.")
            allocation = payment.allocations.get()
            invoice = Invoice.objects.select_for_update().get(pk=allocation.invoice_id)
            invoice.paid_amount += amount - payment.amount
            _recalculate_invoice_status(invoice)
            invoice.save(update_fields=["paid_amount", "status", "updated_at"])
            allocation.amount = amount
            allocation.save(update_fields=["amount"])
            payment.amount = amount
        for name in EDITABLE_FIELDS:
            if name in changes:
                setattr(payment, name, changes[name])
        payment.save()
        AuditLog.objects.create(
            actor=actor,
            action=AuditAction.UPDATE,
            object_type="Payment",
            object_id=str(payment.pk),
            object_repr=str(payment),
            snapshot_json=before,
            reason="Payment corrected",
        )
    return payment


def delete_payment(payment: Payment, actor) -> None:
    """Remove a payment recorded by mistake; the periods it paid are owed again."""
    reason = "Deleted as recorded in error"
    with transaction.atomic():
        for allocation in payment.allocations.select_related("invoice"):
            allocation.invoice.refresh_from_db()
            remove_allocation(allocation, reason, actor)
        hard_delete_payment(payment, reason, actor)
