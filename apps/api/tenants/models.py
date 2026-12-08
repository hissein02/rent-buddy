from decimal import Decimal

from django.conf import settings
from django.core.validators import MinValueValidator
from django.db import models


class Tenant(models.Model):
    first_name = models.CharField(max_length=100, blank=True)
    last_name = models.CharField(max_length=100, blank=True)
    company_name = models.CharField(max_length=200, blank=True)
    is_company = models.BooleanField(default=False)
    email = models.EmailField(blank=True)
    phone = models.CharField(max_length=50, blank=True)
    id_number = models.CharField(max_length=100, blank=True)
    address = models.TextField(blank=True)
    notes = models.TextField(blank=True)
    # Lets a standard account see a tenant it added before any lease exists.
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="created_tenants",
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["last_name", "first_name", "company_name"]

    def __str__(self):
        return self.display_name

    @property
    def display_name(self):
        if self.is_company:
            return self.company_name or f"Company #{self.pk}"
        return f"{self.first_name} {self.last_name}".strip() or f"Tenant #{self.pk}"


class Currency(models.TextChoices):
    XAF = "XAF", "CFA Franc BEAC"
    EUR = "EUR", "Euro"
    USD = "USD", "US Dollar"


class LeaseStatus(models.TextChoices):
    DRAFT = "draft", "Draft"
    ACTIVE = "active", "Active"
    EXPIRED = "expired", "Expired"
    TERMINATED = "terminated", "Terminated"


class Lease(models.Model):
    unit = models.ForeignKey(
        "portfolio.Unit",
        on_delete=models.PROTECT,
        related_name="leases",
    )
    tenant = models.ForeignKey(Tenant, on_delete=models.PROTECT, related_name="leases")

    # Status
    status = models.CharField(
        max_length=20,
        choices=LeaseStatus.choices,
        default=LeaseStatus.DRAFT,
    )

    # Dates
    start_date = models.DateField()
    end_date = models.DateField(null=True, blank=True)

    # Billing
    # Unit price: what one month of this lease costs. The amount billed for a
    # period is this multiplied by billing_interval_months (the line quantity),
    # which is what keeps invoice lines expressible as qty x unit price.
    rent_unit_price = models.DecimalField(
        max_digits=14,
        decimal_places=2,
        validators=[MinValueValidator(Decimal("0"))],
        help_text="Rent for one month. Billed amount = this x billing interval.",
    )
    currency = models.CharField(max_length=3, choices=Currency.choices, default=Currency.XAF)
    billing_interval_months = models.PositiveIntegerField(
        default=1,
        validators=[MinValueValidator(1)],
    )
    # Audit
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="created_leases",
    )
    notes = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"Lease #{self.pk} \u2013 {self.tenant.display_name} @ {self.unit}"

    @property
    def rent_period_total(self):
        """Amount invoiced for one billing period: unit price x quantity."""
        return self.rent_unit_price * self.billing_interval_months
