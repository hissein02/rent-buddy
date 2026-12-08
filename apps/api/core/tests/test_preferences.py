from decimal import Decimal

from django.contrib.auth import get_user_model

from rest_framework.test import APIClient

import pytest
from rest_framework_simplejwt.tokens import RefreshToken

from core.models import format_number

pytestmark = pytest.mark.django_db
User = get_user_model()
ME = "/api/v1/auth/me/"


def signed_in(username, role):
    user = User.objects.create_user(username=username, password="longpassword", role=role)
    client = APIClient()
    client.credentials(HTTP_AUTHORIZATION=f"Bearer {RefreshToken.for_user(user).access_token}")
    return user, client


@pytest.mark.parametrize("role", ["admin", "standard"])
def test_preferences_are_saved_on_the_account(role):
    _user, client = signed_in("me", role)
    assert client.get(ME).data["theme"] == "light"
    body = {"language": "fr", "theme": "dark", "start_page": "dashboard", "first_name": "Ada"}
    assert client.patch(ME, body).status_code == 200
    # A different device signing in to the same account sees the same choices.
    assert {k: client.get(ME).data[k] for k in body} == body


def test_preferences_are_per_account():
    _a, first = signed_in("a", "standard")
    _b, second = signed_in("b", "standard")
    first.patch(ME, {"theme": "dark"})
    assert second.get(ME).data["theme"] == "light"


def test_numbers_default_to_the_us_style_and_can_be_changed():
    _user, client = signed_in("me", "standard")
    assert client.get(ME).data["number_format"] == "us"
    assert client.patch(ME, {"number_format": "fr"}).status_code == 200
    assert client.get(ME).data["number_format"] == "fr"
    assert client.patch(ME, {"number_format": "de"}).status_code == 400


@pytest.mark.parametrize(
    "amount,us,french",
    [
        ("1000000.00", "1,000,000", "1\u202f000\u202f000"),
        ("1234.90", "1,234", "1\u202f234"),
        ("100", "100", "100"),
    ],
)
def test_amounts_quoted_by_the_server_follow_the_preference(amount, us, french):
    assert format_number(Decimal(amount), "us") == us
    assert format_number(Decimal(amount), "fr") == french


@pytest.mark.parametrize("body", [{"theme": "neon"}, {"language": "de"}, {"start_page": "users"}])
def test_unknown_values_are_refused(body):
    _user, client = signed_in("me", "standard")
    assert client.patch(ME, body).status_code == 400


def test_the_profile_cannot_be_used_to_gain_rights():
    user, client = signed_in("me", "standard")
    client.patch(ME, {"role": "admin", "username": "boss", "is_active": False}, format="json")
    user.refresh_from_db()
    assert (user.role, user.username, user.is_active) == ("standard", "me", True)


def test_only_admins_can_rename_the_app():
    _a, admin = signed_in("a", "admin")
    _b, owner = signed_in("b", "standard")
    url = "/api/v1/settings/company/"
    assert owner.put(url, {"display_name": "Mine"}, format="json").status_code == 403
    assert admin.put(url, {"display_name": "myLaborde"}, format="json").status_code == 200
    assert owner.get("/api/v1/branding/").data["display_name"] == "myLaborde"


def test_people_land_on_the_overview_unless_they_choose_otherwise():
    _user, client = signed_in("me", "standard")
    assert client.get(ME).data["start_page"] == "dashboard"
    client.patch(ME, {"start_page": "schedule"})
    assert client.get(ME).data["start_page"] == "schedule"
