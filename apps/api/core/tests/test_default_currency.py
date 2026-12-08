from datetime import date

from django.contrib.auth import get_user_model

from rest_framework.test import APIClient

import pytest

from portfolio.tests.factories import UnitFactory
from tenants.tests.factories import TenantFactory

pytestmark = pytest.mark.django_db
User = get_user_model()
API = "/api/v1"


def signed_in(role="admin"):
    user = User.objects.create_user(username="me", password="x", role=role)
    client = APIClient()
    client.force_authenticate(user)
    return client


def new_lease(client, **extra):
    body = {
        "unit": UnitFactory().pk,
        "tenant": TenantFactory().pk,
        "start_date": str(date.today()),
        "rent_unit_price": "100",
        **extra,
    }
    return client.post(f"{API}/leases/", body)


def test_the_default_currency_is_us_dollars():
    client = signed_in()
    assert client.get(f"{API}/auth/me/").data["default_currency"] == "USD"
    assert new_lease(client).data["currency"] == "USD"


@pytest.mark.parametrize("currency", ["EUR", "XAF"])
def test_new_leases_follow_the_preference(currency):
    client = signed_in()
    assert client.patch(f"{API}/auth/me/", {"default_currency": currency}).status_code == 200
    assert new_lease(client).data["currency"] == currency
    # Choosing another one for a particular lease still wins.
    assert new_lease(client, currency="USD").data["currency"] == "USD"


def test_unknown_currencies_are_refused():
    client = signed_in()
    assert client.patch(f"{API}/auth/me/", {"default_currency": "GBP"}).status_code == 400


def test_an_empty_year_is_shown_in_the_preferred_currency():
    client = signed_in()
    client.patch(f"{API}/auth/me/", {"default_currency": "EUR"})
    assert client.get(f"{API}/reports/yearly/").data["series"][0]["currency"] == "EUR"
