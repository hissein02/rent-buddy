from django.contrib.auth import get_user_model

from rest_framework.test import APIClient

import pytest

pytestmark = pytest.mark.django_db
User = get_user_model()
API = "/api/v1"


def admin_client():
    client = APIClient()
    client.force_authenticate(User.objects.create_user(username="boss", password="x", role="admin"))
    return client


def test_the_two_roles_are_admin_and_standard():
    admin = admin_client()
    made = admin.post(f"{API}/users/", {"username": "new", "password": "longpassword"})
    assert made.data["role"] == "standard"
    refused = admin.post(
        f"{API}/users/", {"username": "old", "password": "longpassword", "role": "owner"}
    )
    assert refused.status_code == 400


@pytest.mark.parametrize("path,extra", [("tenants", {}), ("owners", {})])
def test_email_is_optional_for_tenants_and_owners(path, extra):
    admin = admin_client()
    made = admin.post(f"{API}/{path}/", {"last_name": "NoMail", **extra})
    assert made.status_code == 201, made.data
    assert made.data["email"] == ""
    # An address can still be removed later, and a bad one is still refused.
    assert admin.patch(f"{API}/{path}/{made.data['id']}/", {"email": ""}).status_code == 200
    assert (
        admin.patch(f"{API}/{path}/{made.data['id']}/", {"email": "not-an-address"}).status_code
        == 400
    )
