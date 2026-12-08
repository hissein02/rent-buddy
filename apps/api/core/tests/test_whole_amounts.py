"""Amounts are whole units, rounded down."""

from datetime import date, timedelta
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.core.management import call_command

from rest_framework.test import APIClient

import pytest

from billing.models import Invoice, Payment
from billing.services.invoice_service import generate_invoice
from portfolio.tests.factories import UnitFactory
from tenants.models import Lease, LeaseStatus
from tenants.tests.factories import LeaseFactory, TenantFactory, UserFactory

pytestmark = pytest.mark.django_db
API = "/api/v1"


@pytest.fixture
def admin():
    user = get_user_model().objects.create_user(username="boss", password="x", role="admin")
    client = APIClient()
    client.force_authenticate(user)
    return client


def test_rent_and_payments_are_rounded_down(admin):
    made = admin.post(
        f"{API}/leases/",
        {
            "unit": UnitFactory().pk,
            "tenant": TenantFactory().pk,
            "start_date": str(date.today().replace(day=1)),
            "rent_unit_price": "999.99",
        },
    )
    assert made.data["rent_unit_price"] == "999.00"
    admin.post(f"{API}/leases/{made.data['id']}/activate/")
    body = {"lease_id": made.data["id"], "period_start": str(date.today().replace(day=1))}
    paid = admin.post(f"{API}/reports/payment-schedule/mark-paid/", {**body, "amount": "500.90"})
    assert paid.status_code == 200, paid.data
    assert Payment.objects.get().amount == Decimal("500")
    edited = admin.patch(
        f"{API}/reports/payments/{Payment.objects.get().pk}/", {"amount": "999.50"}
    )
    assert edited.status_code == 200, edited.data
    invoice = Invoice.objects.get()
    assert (invoice.paid_amount, invoice.status) == (Decimal("999"), "paid")


@pytest.mark.parametrize("amount", ["0.99", "0", "-1"])
def test_less_than_one_unit_is_not_an_amount(admin, amount):
    lease = LeaseFactory(status=LeaseStatus.ACTIVE, start_date=date.today())
    body = {"lease_id": lease.pk, "period_start": str(date.today()), "amount": amount}
    assert admin.post(f"{API}/reports/payment-schedule/mark-paid/", body).status_code == 400
    assert not Payment.objects.exists()


def test_a_part_period_is_rounded_down():
    start = date(2025, 1, 1)
    lease = LeaseFactory(
        status=LeaseStatus.ACTIVE,
        start_date=start,
        end_date=start + timedelta(days=9),
        rent_unit_price=Decimal("1000"),
    )
    # 10 of 31 days is 322.58
    assert generate_invoice(lease, start, UserFactory()).total_amount == Decimal("322")


def test_demo_data_covers_whole_years_with_mixed_frequencies():
    call_command("seed_data")
    year = date.today().year - 1
    months = set(
        Invoice.objects.filter(due_date__year=year).values_list("due_date__month", flat=True)
    )
    assert months == set(range(1, 13))
    assert set(Lease.objects.values_list("billing_interval_months", flat=True)) == {1, 3, 6, 12}
    totals = {
        month: sum(
            i.total_amount
            for i in Invoice.objects.filter(due_date__year=year, due_date__month=month)
        )
        for month in range(1, 13)
    }
    assert len(set(totals.values())) >= 5  # the chart is not flat
    assert all(i.total_amount % 1 == 0 and i.paid_amount % 1 == 0 for i in Invoice.objects.all())
