"""Regression tests for problems found in the audit."""
import threading
import time
from datetime import date, timedelta
from decimal import Decimal

import pytest
from dateutil.relativedelta import relativedelta
from django.db import connection
from rest_framework.test import APIClient

from billing.models import Invoice, InvoiceStatus
from billing.services import invoice_service
from core.models import User
from portfolio.models import Owner, Property, Unit
from tenants.models import Lease, LeaseStatus, Tenant

API = "/api/v1"
FIRST = date.today().replace(day=1)


def make_lease(unit=None, status=LeaseStatus.ACTIVE, **extra):
    admin = User.objects.get_or_create(username="boss", defaults={"role": "admin"})[0]
    if unit is None:
        owner = Owner.objects.create(last_name="O")
        prop = Property.objects.create(name="P", owner=owner, address_line1="1", city="N")
        unit = Unit.objects.create(building=prop, name="A")
    values = {
        "unit": unit, "tenant": Tenant.objects.create(last_name="T", email="t@x.io"),
        "status": status, "start_date": FIRST - relativedelta(months=3),
        "rent_unit_price": Decimal("1000"), "created_by": admin, **extra,
    }
    return Lease.objects.create(**values)


@pytest.fixture
def client(db):
    admin = User.objects.get_or_create(username="boss", defaults={"role": "admin"})[0]
    api = APIClient()
    api.force_authenticate(user=admin)
    return api


def test_ended_lease_still_records_the_months_before_it_ended(client):
    lease = make_lease(end_date=FIRST - timedelta(days=1))
    client.get(f"{API}/reports/dashboard/")
    assert Invoice.objects.filter(lease=lease).count() == 3


def test_a_unit_cannot_have_two_active_leases(client):
    first = make_lease()
    second = make_lease(unit=first.unit, status=LeaseStatus.DRAFT)
    assert client.post(f"{API}/leases/{second.pk}/activate/").status_code == 400


def test_status_cannot_be_changed_by_editing_the_lease(client):
    first = make_lease()
    second = make_lease(unit=first.unit, status=LeaseStatus.DRAFT)
    client.patch(f"{API}/leases/{second.pk}/", {"status": "active"})
    second.refresh_from_db()
    assert second.status == LeaseStatus.DRAFT


def test_end_date_before_start_date_is_refused(client):
    lease = make_lease()
    response = client.patch(
        f"{API}/leases/{lease.pk}/", {"end_date": str(lease.start_date - timedelta(days=1))}
    )
    assert response.status_code == 400


def test_nothing_is_owed_for_periods_after_termination(client):
    lease = make_lease()
    client.get(f"{API}/reports/dashboard/")  # creates 4 monthly records
    ended = FIRST - relativedelta(months=1) - timedelta(days=1)
    response = client.post(
        f"{API}/leases/{lease.pk}/terminate/",
        {"reason": "left", "termination_date": str(ended)},
    )
    assert response.status_code == 200
    owed = Invoice.objects.filter(lease=lease).exclude(status=InvoiceStatus.VOID)
    assert all(invoice.period_start <= ended for invoice in owed)
    assert owed.count() == 2


@pytest.mark.django_db(transaction=True)
def test_two_page_loads_at_once_do_not_bill_a_month_twice(monkeypatch):
    lease = make_lease()
    real = invoice_service._next_invoice_number

    def slow():
        time.sleep(0.3)  # widen the gap between "is it there?" and "create it"
        return real()

    monkeypatch.setattr(invoice_service, "_next_invoice_number", slow)

    def run():
        try:
            invoice_service.generate_invoice(lease, FIRST, lease.created_by)
        finally:
            connection.close()

    threads = [threading.Thread(target=run) for _ in range(2)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()
    assert Invoice.objects.filter(lease=lease, period_start=FIRST).count() == 1


@pytest.mark.django_db(transaction=True)
def test_a_failed_request_saves_nothing(monkeypatch):
    admin = User.objects.create_user(username="a", password="x", role="admin")
    api = APIClient()
    api.force_authenticate(user=admin)

    from portfolio.serializers import OwnerSerializer

    real = OwnerSerializer.create

    def create_then_crash(self, data):
        real(self, data)
        raise RuntimeError("crash after writing")

    monkeypatch.setattr(OwnerSerializer, "create", create_then_crash)
    response = api.post(f"{API}/owners/", {"last_name": "Half"})
    assert response.status_code == 500
    assert not Owner.objects.exists()


def test_resetting_a_password_ends_existing_sessions(client):
    owner = Owner.objects.create(last_name="R")
    url = f"{API}/owners/{owner.pk}/access/"
    client.post(url, {"username": "rel", "password": "firstpassword"})
    anon = APIClient()
    tokens = anon.post(f"{API}/auth/login/", {"username": "rel", "password": "firstpassword"}).data
    client.post(url, {"username": "rel", "password": "secondpassword"})
    refreshed = anon.post(f"{API}/auth/token/refresh/", {"refresh": tokens["refresh"]})
    assert refreshed.status_code == 401


def test_repeated_wrong_passwords_are_slowed_down(db):
    anon = APIClient()
    codes = [
        anon.post(f"{API}/auth/login/", {"username": "boss", "password": "no"}).status_code
        for _ in range(15)
    ]
    assert 429 in codes


def test_month_end_leases_keep_their_day(client):
    from tenants.models import BillingCycleAnchor

    lease = make_lease(start_date=date(2025, 1, 31), billing_cycle_anchor=BillingCycleAnchor.LEASE_START)
    client.get(f"{API}/reports/dashboard/")
    starts = list(
        Invoice.objects.filter(lease=lease).order_by("period_start")
        .values_list("period_start", flat=True)[:4]
    )
    assert starts == [date(2025, 1, 31), date(2025, 2, 28), date(2025, 3, 31), date(2025, 4, 30)]


def test_months_recorded_on_a_drifted_date_are_not_billed_again(client):
    lease = make_lease(start_date=date(2025, 1, 31))
    # What the old code produced: February's period moved March to the 28th.
    invoice_service.generate_invoice(lease, date(2025, 3, 28), lease.created_by)
    invoice_service.generate_invoice(lease, date(2025, 3, 31), lease.created_by)
    assert Invoice.objects.filter(lease=lease, period_start__month=3).count() == 1


def test_a_lease_past_its_end_date_closes_and_frees_the_unit(client):
    lease = make_lease(end_date=date.today() - timedelta(days=1))
    client.get(f"{API}/reports/dashboard/")
    lease.refresh_from_db()
    assert lease.status == LeaseStatus.EXPIRED
    assert not lease.unit.is_occupied


def test_extending_a_closed_lease_reopens_it(client):
    lease = make_lease(status=LeaseStatus.EXPIRED, end_date=date.today() - timedelta(days=1))
    later = date.today() + timedelta(days=90)
    assert client.patch(f"{API}/leases/{lease.pk}/", {"end_date": str(later)}).status_code == 200
    lease.refresh_from_db()
    assert lease.status == LeaseStatus.ACTIVE


def test_a_closed_lease_cannot_reopen_onto_an_occupied_unit(client):
    old = make_lease(status=LeaseStatus.EXPIRED, end_date=date.today() - timedelta(days=1))
    make_lease(unit=old.unit)
    later = date.today() + timedelta(days=90)
    response = client.patch(f"{API}/leases/{old.pk}/", {"end_date": str(later)})
    assert response.status_code == 400
    old.refresh_from_db()
    assert old.end_date < date.today()


def test_future_termination_bills_until_that_date(client):
    lease = make_lease()
    later = date.today() + timedelta(days=75)
    response = client.post(
        f"{API}/leases/{lease.pk}/terminate/", {"reason": "notice", "termination_date": str(later)}
    )
    assert response.status_code == 200
    lease.refresh_from_db()
    assert (lease.status, lease.end_date) == (LeaseStatus.ACTIVE, later)
    # Once the date has passed it ends as terminated, not merely expired.
    Lease.objects.filter(pk=lease.pk).update(end_date=date.today() - timedelta(days=1))
    client.get(f"{API}/reports/dashboard/")
    lease.refresh_from_db()
    assert lease.status == LeaseStatus.TERMINATED


def test_ended_leases_stay_visible_in_the_schedule(client):
    lease = make_lease(end_date=FIRST - timedelta(days=1))
    data = client.get(f"{API}/reports/payment-schedule/").data
    periods = data["properties"][0]["units"][0]["periods"]
    assert data["properties"][0]["units"][0]["lease_id"] == lease.pk
    assert sum(p["invoice_id"] is not None for p in periods) == 3
    assert not any(p["status"] == "future" for p in periods)


def test_resetting_a_password_cuts_off_the_current_session_at_once(client):
    owner = Owner.objects.create(last_name="R")
    url = f"{API}/owners/{owner.pk}/access/"
    client.post(url, {"username": "rel", "password": "firstpassword"})
    anon = APIClient()
    access = anon.post(f"{API}/auth/login/", {"username": "rel", "password": "firstpassword"}).data["access"]
    anon.credentials(HTTP_AUTHORIZATION=f"Bearer {access}")
    assert anon.get(f"{API}/properties/").status_code == 200
    client.post(url, {"username": "rel", "password": "secondpassword"})
    assert anon.get(f"{API}/properties/").status_code == 401
