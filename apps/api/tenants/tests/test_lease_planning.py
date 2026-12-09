from datetime import date, timedelta

from django.core.management import call_command
from django.urls import reverse

import pytest

from portfolio.tests.factories import UnitFactory
from tenants.models import LeaseStatus
from tenants.services import close_ended_leases
from tenants.tests.factories import LeaseFactory, TenantFactory

TODAY = date.today()


def day(offset: int) -> date:
    return TODAY + timedelta(days=offset)


def payload(unit, start, end=None):
    return {
        "unit": unit.pk,
        "tenant": TenantFactory().pk,
        "start_date": start.isoformat(),
        "end_date": end.isoformat() if end else None,
        "rent_unit_price": 100,
    }


@pytest.mark.django_db
class TestLeaseOverlap:
    def test_lease_after_the_current_one_is_allowed(self, admin_client):
        unit = UnitFactory()
        LeaseFactory(unit=unit, status=LeaseStatus.ACTIVE, start_date=day(-100), end_date=day(30))
        resp = admin_client.post(
            reverse("lease-list"), payload(unit, day(31), day(400)), format="json"
        )
        assert resp.status_code == 201

    def test_start_on_the_last_day_of_another_lease_is_refused(self, admin_client):
        unit = UnitFactory()
        LeaseFactory(unit=unit, status=LeaseStatus.ACTIVE, start_date=day(-100), end_date=day(30))
        resp = admin_client.post(
            reverse("lease-list"), payload(unit, day(30), day(90)), format="json"
        )
        assert resp.status_code == 400
        assert "start_date" in resp.data

    def test_lease_without_an_end_blocks_later_starts(self, admin_client):
        unit = UnitFactory()
        LeaseFactory(unit=unit, status=LeaseStatus.ACTIVE, start_date=day(-10), end_date=None)
        resp = admin_client.post(
            reverse("lease-list"), payload(unit, day(100), day(200)), format="json"
        )
        assert resp.status_code == 400

    def test_new_lease_running_into_a_planned_one_is_refused(self, admin_client):
        unit = UnitFactory()
        LeaseFactory(unit=unit, status=LeaseStatus.ACTIVE, start_date=day(100), end_date=day(200))
        resp = admin_client.post(
            reverse("lease-list"), payload(unit, day(10), day(150)), format="json"
        )
        assert resp.status_code == 400
        assert "end_date" in resp.data
        resp = admin_client.post(reverse("lease-list"), payload(unit, day(10)), format="json")
        assert resp.status_code == 400

    def test_past_lease_fitting_before_the_current_one_is_allowed(self, admin_client):
        unit = UnitFactory()
        LeaseFactory(unit=unit, status=LeaseStatus.ACTIVE, start_date=day(-100), end_date=None)
        resp = admin_client.post(
            reverse("lease-list"), payload(unit, day(-400), day(-101)), format="json"
        )
        assert resp.status_code == 201

    def test_ended_leases_still_protect_their_dates(self, admin_client):
        unit = UnitFactory()
        LeaseFactory(
            unit=unit, status=LeaseStatus.EXPIRED, start_date=day(-200), end_date=day(-100)
        )
        resp = admin_client.post(
            reverse("lease-list"), payload(unit, day(-150), day(-120)), format="json"
        )
        assert resp.status_code == 400

    def test_other_units_are_unaffected(self, admin_client):
        LeaseFactory(status=LeaseStatus.ACTIVE, start_date=day(-10), end_date=None)
        resp = admin_client.post(
            reverse("lease-list"), payload(UnitFactory(), day(-10)), format="json"
        )
        assert resp.status_code == 201

    def test_extending_the_end_into_the_next_lease_is_refused(self, admin_client):
        unit = UnitFactory()
        first = LeaseFactory(
            unit=unit, status=LeaseStatus.ACTIVE, start_date=day(-100), end_date=day(30)
        )
        LeaseFactory(unit=unit, status=LeaseStatus.ACTIVE, start_date=day(31), end_date=day(400))
        resp = admin_client.patch(
            reverse("lease-detail", args=[first.pk]), {"end_date": day(60).isoformat()}
        )
        assert resp.status_code == 400
        resp = admin_client.patch(
            reverse("lease-detail", args=[first.pk]), {"end_date": day(20).isoformat()}
        )
        assert resp.status_code == 200


@pytest.mark.django_db
class TestOccupancy:
    def test_planned_lease_does_not_make_the_unit_occupied(self):
        unit = UnitFactory()
        LeaseFactory(unit=unit, status=LeaseStatus.ACTIVE, start_date=day(10))
        assert not unit.is_occupied

    def test_current_lease_does(self):
        unit = UnitFactory()
        LeaseFactory(unit=unit, status=LeaseStatus.ACTIVE, start_date=day(-10))
        assert unit.is_occupied


@pytest.mark.django_db
class TestExpire:
    def test_expire_on_the_end_date(self, admin_client):
        lease = LeaseFactory(status=LeaseStatus.ACTIVE, start_date=day(-60), end_date=TODAY)
        resp = admin_client.post(reverse("lease-expire", args=[lease.pk]))
        assert resp.status_code == 200
        assert resp.data["status"] == "expired"

    def test_expire_before_the_end_date_is_refused(self, admin_client):
        lease = LeaseFactory(status=LeaseStatus.ACTIVE, start_date=day(-60), end_date=day(1))
        resp = admin_client.post(reverse("lease-expire", args=[lease.pk]))
        assert resp.status_code == 400
        lease.refresh_from_db()
        assert lease.status == LeaseStatus.ACTIVE


@pytest.mark.django_db
class TestAutomaticClose:
    def test_ended_lease_closes_even_with_rent_unpaid(self, admin_user):
        lease = LeaseFactory(status=LeaseStatus.ACTIVE, start_date=day(-60), end_date=day(-30))
        close_ended_leases(admin_user, type(lease).objects.filter(pk=lease.pk))
        lease.refresh_from_db()
        assert lease.status == LeaseStatus.EXPIRED
        assert lease.invoices.exists()

    def test_lease_ending_today_stays_active(self, admin_user):
        lease = LeaseFactory(status=LeaseStatus.ACTIVE, start_date=day(-60), end_date=TODAY)
        close_ended_leases(admin_user, type(lease).objects.filter(pk=lease.pk))
        lease.refresh_from_db()
        assert lease.status == LeaseStatus.ACTIVE

    def test_opening_the_list_closes_ended_leases(self, admin_client):
        lease = LeaseFactory(status=LeaseStatus.ACTIVE, start_date=day(-60), end_date=day(-30))
        assert admin_client.get(reverse("lease-list")).status_code == 200
        lease.refresh_from_db()
        assert lease.status == LeaseStatus.EXPIRED

    def test_scheduled_command_closes_ended_leases_and_records_rent(self, db):
        ended = LeaseFactory(status=LeaseStatus.ACTIVE, start_date=day(-60), end_date=day(-30))
        running = LeaseFactory(status=LeaseStatus.ACTIVE, start_date=day(-60), end_date=None)
        call_command("sync_rent")
        ended.refresh_from_db()
        assert ended.status == LeaseStatus.EXPIRED
        assert running.invoices.exists()


@pytest.mark.django_db
class TestUpcomingFilter:
    def test_splits_started_and_future_leases(self, admin_client):
        started = LeaseFactory(status=LeaseStatus.ACTIVE, start_date=day(-5))
        future = LeaseFactory(status=LeaseStatus.ACTIVE, start_date=day(5))

        def ids(upcoming):
            resp = admin_client.get(
                reverse("lease-list"), {"status": "active", "upcoming": upcoming}
            )
            return {row["id"] for row in resp.data["results"]}

        assert ids("true") == {future.pk}
        assert ids("false") == {started.pk}
