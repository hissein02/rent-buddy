"""Rent due (Invoice), money received (Payment) and which pays what (Allocation)."""
from decimal import Decimal

from django.conf import settings
from django.core.validators import MinValueValidator
from django.db import models

from tenants.models import Currency


class InvoiceStatus(models.TextChoices):
    ISSUED = "issued", "Due"
    PARTIALLY_PAID = "partially_paid", "Partly paid"
    PAID = "paid", "Paid"
    VOID = "void", "Cancelled"


class PaymentStatus(models.TextChoices):
    POSTED = "posted", "Posted"
    VOID = "void", "Void"


class PaymentMethod(models.TextChoices):
    CASH = "cash", "Cash"
    BANK_TRANSFER = "bank_transfer", "Bank Transfer"
    CHECK = "check", "Check"
    MOBILE_MONEY = "mobile_money", "Mobile Money"
    OTHER = "other", "Other"


class Invoice(models.Model):
    """The rent due for one period of a lease. No document is ever produced."""

    lease = models.ForeignKey("tenants.Lease", on_delete=models.PROTECT, related_name="invoices")
    period_start = models.DateField()
    period_end = models.DateField()
    due_date = models.DateField()
    currency = models.CharField(max_length=3, choices=Currency.choices)
    total_amount = models.DecimalField(max_digits=14, decimal_places=2)
    paid_amount = models.DecimalField(max_digits=14, decimal_places=2, default=Decimal("0"))
    status = models.CharField(
        max_length=20, choices=InvoiceStatus.choices, default=InvoiceStatus.ISSUED
    )
    void_reason = models.TextField(blank=True)
    voided_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True,
        on_delete=models.SET_NULL, related_name="voided_invoices",
    )
    voided_at = models.DateTimeField(null=True, blank=True)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="created_invoices"
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-due_date", "-created_at"]
        indexes = [
            models.Index(fields=["due_date", "status"]),
            models.Index(fields=["lease", "period_start"]),
        ]

    @property
    def balance(self):
        return self.total_amount - self.paid_amount

    def __str__(self):
        return f"Rent of {self.period_start} for lease #{self.lease_id}"


class Payment(models.Model):
    lease = models.ForeignKey(
        "tenants.Lease",
        on_delete=models.PROTECT,
        related_name="payments",
    )
    amount = models.DecimalField(
        max_digits=14,
        decimal_places=2,
        validators=[MinValueValidator(Decimal("0.01"))],
    )
    currency = models.CharField(max_length=3, choices=Currency.choices)
    payment_date = models.DateField()
    payment_method = models.CharField(
        max_length=20,
        choices=PaymentMethod.choices,
        default=PaymentMethod.CASH,
    )
    notes = models.TextField(blank=True)
    status = models.CharField(
        max_length=20,
        choices=PaymentStatus.choices,
        default=PaymentStatus.POSTED,
    )
    void_reason = models.TextField(blank=True)
    voided_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="voided_payments",
    )
    voided_at = models.DateTimeField(null=True, blank=True)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="created_payments",
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-payment_date", "-created_at"]
        indexes = [
            # Lease balance queries exclude void payments.
            models.Index(fields=["lease", "status"]),
            models.Index(fields=["payment_date"]),
        ]

    @property
    def allocated_amount(self):
        return (
            self.allocations.filter(
                invoice__status__in=[
                    InvoiceStatus.ISSUED,
                    InvoiceStatus.PARTIALLY_PAID,
                    InvoiceStatus.PAID,
                ]
            ).aggregate(total=models.Sum("amount"))["total"]
            or Decimal("0")
        )

    @property
    def unallocated_amount(self):
        if self.status == PaymentStatus.VOID:
            return Decimal("0")
        return self.amount - self.allocated_amount

    def __str__(self):
        return f"Payment #{self.pk} - {self.amount} {self.currency} ({self.payment_date})"


class Allocation(models.Model):
    payment = models.ForeignKey(Payment, on_delete=models.PROTECT, related_name="allocations")
    invoice = models.ForeignKey(Invoice, on_delete=models.PROTECT, related_name="allocations")
    amount = models.DecimalField(
        max_digits=14,
        decimal_places=2,
        validators=[MinValueValidator(Decimal("0.01"))],
    )
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="created_allocations",
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = [("payment", "invoice")]
        ordering = ["-created_at"]

    def __str__(self):
        return (
            f"Allocation {self.amount} from Payment#{self.payment_id} "
            f"to Invoice#{self.invoice_id}"
        )
