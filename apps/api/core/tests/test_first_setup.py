from django.contrib.auth import get_user_model
from django.core.management import call_command

from rest_framework.test import APIClient

import pytest

from billing.models import Invoice
from portfolio.models import Property
from tenants.models import Lease

pytestmark = pytest.mark.django_db
User = get_user_model()
API = "/api/v1"
SETUP = f"{API}/auth/setup/"
FIRST = {"username": "chief", "password": "a-long-password-9", "first_name": "Ada"}


def test_a_new_installation_asks_for_its_first_admin():
    client = APIClient()
    assert client.get(SETUP).data == {"needed": True, "code_required": False}

    made = client.post(SETUP, FIRST)
    assert made.status_code == 201, made.data
    user = User.objects.get(username="chief")
    assert (user.role, user.is_superuser, user.is_staff, user.is_active) == (
        "admin",
        True,
        True,
        True,
    )
    # Signed in straight away.
    client.credentials(HTTP_AUTHORIZATION=f"Bearer {made.data['access']}")
    assert client.get(f"{API}/auth/me/").data["username"] == "chief"


@pytest.mark.parametrize("state", [{}, {"is_active": False}, {"role": "standard"}])
def test_setup_is_closed_once_any_account_exists(state):
    User.objects.create_user(username="someone", password="x", **{"role": "admin", **state})
    client = APIClient()
    assert client.get(SETUP).data["needed"] is False
    assert client.post(SETUP, FIRST).status_code == 403
    assert not User.objects.filter(username="chief").exists()


@pytest.mark.parametrize(
    "body",
    [
        {**FIRST, "password": "short"},
        {**FIRST, "username": ""},
        {**FIRST, "username": "System"},
    ],
)
def test_setup_checks_what_it_is_given(body):
    assert APIClient().post(SETUP, body).status_code == 400
    assert not User.objects.exists()


def test_a_server_can_require_a_setup_code(settings):
    settings.SETUP_TOKEN = "only-i-know-this"
    client = APIClient()
    assert client.get(SETUP).data["code_required"] is True
    assert client.post(SETUP, FIRST).status_code == 400
    assert client.post(SETUP, {**FIRST, "code": "guess"}).status_code == 400
    assert not User.objects.exists()
    assert client.post(SETUP, {**FIRST, "code": "only-i-know-this"}).status_code == 201


def test_demo_data_creates_nothing_anyone_can_sign_in_with():
    call_command("seed_data")
    assert Property.objects.exists() and Lease.objects.exists() and Invoice.objects.exists()
    assert set(Lease.objects.values_list("currency", flat=True)) == {"USD"}
    assert set(Invoice.objects.values_list("status", flat=True)) == {
        "paid",
        "partially_paid",
        "issued",
    }
    users = list(User.objects.all())
    assert [u.username for u in users] == ["system"]
    system = users[0]
    assert not system.is_active and not system.has_usable_password() and not system.is_superuser
    # The app still asks for a first admin afterwards.
    assert APIClient().get(SETUP).data["needed"] is True


def test_demo_data_can_be_loaded_twice():
    call_command("seed_data")
    before = (Property.objects.count(), Lease.objects.count(), Invoice.objects.count())
    call_command("seed_data")
    assert (Property.objects.count(), Lease.objects.count(), Invoice.objects.count()) == before


def test_the_system_account_cannot_be_claimed():
    call_command("seed_data")
    admin = APIClient()
    admin.post(SETUP, FIRST)
    admin.force_authenticate(User.objects.get(username="chief"))
    assert "system" not in [u["username"] for u in admin.get(f"{API}/users/").data["results"]]
    owner = Property.objects.first().owner
    taken = admin.post(
        f"{API}/owners/{owner.pk}/access/", {"username": "system", "password": "takeoverpass"}
    )
    assert taken.status_code == 400
    assert not User.objects.get(username="system").is_active
    renamed = admin.post(f"{API}/users/", {"username": "SYSTEM", "password": "takeoverpass"})
    assert renamed.status_code == 400
