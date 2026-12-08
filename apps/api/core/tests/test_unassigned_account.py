from django.contrib.auth import get_user_model

from rest_framework.test import APIClient

import pytest

pytestmark = pytest.mark.django_db
API = "/api/v1"


def test_an_owner_account_with_nothing_assigned_can_sign_in_and_use_the_app():
    get_user_model().objects.create_user(username="new", password="newpassword", role="standard")
    client = APIClient()
    login = client.post(f"{API}/auth/login/", {"username": "new", "password": "newpassword"})
    assert login.status_code == 200
    client.credentials(HTTP_AUTHORIZATION=f"Bearer {login.data['access']}")
    # Everything the first screens load answers, just with nothing in it.
    for path in [
        "auth/me/",
        "branding/",
        "properties/",
        "owners/",
        "leases/",
        "reports/dashboard/",
    ]:
        assert client.get(f"{API}/{path}").status_code == 200, path
    assert client.get(f"{API}/reports/payment-schedule/").data["properties"] == []
