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
