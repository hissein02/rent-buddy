from django.urls import reverse

import pytest

from portfolio.tests.factories import OwnerFactory, PropertyFactory


@pytest.mark.django_db
class TestOwnerViewSet:
    def test_list_requires_auth(self, api_client):
        resp = api_client.get(reverse("owner-list"))
        assert resp.status_code == 401

    def test_list_returns_owners(self, admin_client):
        OwnerFactory.create_batch(3)
        resp = admin_client.get(reverse("owner-list"))
        assert resp.status_code == 200
        assert resp.data["count"] == 3

    def test_create_owner(self, admin_client):
        resp = admin_client.post(
            reverse("owner-list"),
            {"first_name": "Jean", "last_name": "Dupont", "email": "jean@test.com"},
        )
        assert resp.status_code == 201
        assert resp.data["last_name"] == "Dupont"

    def test_standard_account_can_create(self, standard_client):
        resp = standard_client.post(reverse("owner-list"), {"last_name": "Dupont"})
        assert resp.status_code == 201


@pytest.mark.django_db
class TestPropertyViewSet:
    def test_list(self, admin_client):
        PropertyFactory.create_batch(2)
        resp = admin_client.get(reverse("property-list"))
        assert resp.status_code == 200
        assert resp.data["count"] == 2

    def test_address_and_city_are_optional(self, admin_client):
        resp = admin_client.post(
            reverse("property-list"), {"name": "Plot", "owner": OwnerFactory().pk}
        )
        assert resp.status_code == 201
        assert resp.data["full_address"] == ""


@pytest.mark.django_db
class TestInactiveUnits:
    def test_a_unit_with_a_current_or_upcoming_lease_cannot_be_deactivated(self, admin_client):
        from datetime import date, timedelta

        from tenants.models import LeaseStatus
        from tenants.tests.factories import LeaseFactory

        current = LeaseFactory(status=LeaseStatus.ACTIVE, start_date=date.today())
        upcoming = LeaseFactory(
            status=LeaseStatus.ACTIVE, start_date=date.today() + timedelta(days=30)
        )
        for lease in (current, upcoming):
            resp = admin_client.patch(
                reverse("unit-detail", args=[lease.unit_id]), {"is_active": False}, format="json"
            )
            assert resp.status_code == 400
            assert "is_active" in resp.data

    def test_a_unit_whose_leases_ended_can_be_deactivated(self, admin_client):
        from datetime import date, timedelta

        from tenants.models import LeaseStatus
        from tenants.tests.factories import LeaseFactory

        lease = LeaseFactory(
            status=LeaseStatus.EXPIRED,
            start_date=date.today() - timedelta(days=90),
            end_date=date.today() - timedelta(days=30),
        )
        resp = admin_client.patch(
            reverse("unit-detail", args=[lease.unit_id]), {"is_active": False}, format="json"
        )
        assert resp.status_code == 200

    def test_an_inactive_unit_takes_no_new_lease(self, admin_client):
        from datetime import date

        from portfolio.tests.factories import UnitFactory
        from tenants.tests.factories import TenantFactory

        unit = UnitFactory(is_active=False)
        resp = admin_client.post(
            reverse("lease-list"),
            {
                "unit": unit.pk,
                "tenant": TenantFactory().pk,
                "start_date": str(date.today()),
                "rent_unit_price": 100,
            },
            format="json",
        )
        assert resp.status_code == 400
        assert "unit" in resp.data

    def test_units_can_be_listed_by_active_state(self, admin_client):
        from portfolio.tests.factories import UnitFactory

        on, off = UnitFactory(), UnitFactory(is_active=False)

        def ids(value):
            rows = admin_client.get(reverse("unit-list"), {"is_active": value}).data["results"]
            return {r["id"] for r in rows}

        assert ids("true") == {on.pk}
        assert ids("false") == {off.pk}
