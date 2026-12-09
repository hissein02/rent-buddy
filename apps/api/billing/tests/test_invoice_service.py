from datetime import date, timedelta
from decimal import Decimal

import pytest
from dateutil.relativedelta import relativedelta

from billing.models import Invoice, InvoiceStatus
from billing.services.invoice_service import (
    generate_due_invoices_for_all_active_leases,
    generate_invoice,
    void_invoice,
)
from tenants.models import LeaseStatus
from tenants.tests.factories import LeaseFactory, UserFactory

pytestmark = pytest.mark.django_db
FIRST = date.today().replace(day=1)


def active(**extra):
    values = {
        "status": LeaseStatus.ACTIVE,
        "start_date": FIRST,
        "rent_unit_price": Decimal("1000"),
        **extra,
    }
    return LeaseFactory(**values)


def test_rent_due_is_the_monthly_rent_times_the_interval():
    invoice = generate_invoice(active(billing_interval_months=3), FIRST, UserFactory())
    assert (invoice.total_amount, invoice.status) == (Decimal("3000"), InvoiceStatus.ISSUED)
    assert invoice.period_end == FIRST + relativedelta(months=3) - timedelta(days=1)
    assert invoice.due_date == FIRST


def test_a_period_is_only_recorded_once():
    lease, actor = active(), UserFactory()
    assert generate_invoice(lease, FIRST, actor) == generate_invoice(lease, FIRST, actor)
    assert Invoice.objects.count() == 1


def test_inactive_leases_owe_nothing():
    assert generate_invoice(active(status=LeaseStatus.EXPIRED), FIRST, UserFactory()) is None


def test_a_period_cut_short_by_the_lease_end_is_prorated():
    start = date(2025, 4, 1)
    lease = active(start_date=start, end_date=date(2025, 4, 15))
    invoice = generate_invoice(lease, start, UserFactory())
    assert (invoice.total_amount, invoice.period_end) == (Decimal("500"), date(2025, 4, 15))


def test_catch_up_records_every_missed_period_once():
    active(start_date=FIRST - relativedelta(months=3))
    actor = UserFactory()
    assert len(generate_due_invoices_for_all_active_leases(actor)) == 4
    assert generate_due_invoices_for_all_active_leases(actor) == []


def test_catch_up_stops_at_the_lease_end():
    active(
        start_date=FIRST - relativedelta(months=3),
        end_date=FIRST - relativedelta(months=1) - timedelta(days=1),
    )
    assert len(generate_due_invoices_for_all_active_leases(UserFactory())) == 2


def test_a_cancelled_period_stays_cancelled():
    invoice = generate_invoice(active(), FIRST, UserFactory())
    void_invoice(invoice, "mistake", UserFactory())
    assert invoice.status == InvoiceStatus.VOID
    with pytest.raises(ValueError):
        void_invoice(invoice, "again", UserFactory())
