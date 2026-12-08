from django.contrib.auth import get_user_model

from rest_framework.test import APIClient

import pytest

from notes.models import Note
from portfolio.models import Owner, Property

pytestmark = pytest.mark.django_db
User = get_user_model()
API = "/api/v1"


def login(username, password):
    client = APIClient()
    response = client.post(f"{API}/auth/login/", {"username": username, "password": password})
    if response.status_code == 200:
        client.credentials(HTTP_AUTHORIZATION=f"Bearer {response.data['access']}")
        client.tokens = response.data
    client.login_status = response.status_code
    return client


def make(username, role, password="startpassword"):
    return User.objects.create_user(username=username, password=password, role=role)


@pytest.mark.parametrize("role", ["admin", "standard"])
def test_every_role_can_change_its_own_password(role):
    make("me", role)
    here, elsewhere = login("me", "startpassword"), login("me", "startpassword")
    response = here.post(
        f"{API}/auth/change-password/",
        {"old_password": "startpassword", "new_password": "brandnewpassword"},
    )
    assert response.status_code == 200, response.data
    assert login("me", "brandnewpassword").login_status == 200
    assert login("me", "startpassword").login_status == 401
    # This device carries on with the new tokens; every other session ends.
    here.credentials(HTTP_AUTHORIZATION=f"Bearer {response.data['access']}")
    assert here.get(f"{API}/auth/me/").status_code == 200
    assert elsewhere.get(f"{API}/auth/me/").status_code == 401
    refresh = APIClient().post(
        f"{API}/auth/token/refresh/", {"refresh": elsewhere.tokens["refresh"]}
    )
    assert refresh.status_code == 401


@pytest.mark.parametrize(
    "body",
    [
        {"old_password": "wrong", "new_password": "brandnewpassword"},
        {"old_password": "startpassword", "new_password": "short"},
    ],
)
def test_own_password_change_is_checked(body):
    make("me", "standard")
    assert (
        login("me", "startpassword").post(f"{API}/auth/change-password/", body).status_code == 400
    )
    assert login("me", "startpassword").login_status == 200


def test_admin_reset_ends_the_other_persons_sessions():
    make("boss", "admin")
    target = make("them", "standard")
    theirs = login("them", "startpassword")
    url = f"{API}/users/{target.pk}/set-password/"
    assert (
        login("boss", "startpassword").post(url, {"new_password": "resetpassword"}).status_code
        == 200
    )
    assert theirs.get(f"{API}/auth/me/").status_code == 401
    refresh = APIClient().post(f"{API}/auth/token/refresh/", {"refresh": theirs.tokens["refresh"]})
    assert refresh.status_code == 401
    assert login("them", "resetpassword").login_status == 200


@pytest.mark.parametrize("role", ["standard"])
def test_only_admins_manage_users(role):
    make("me", role)
    other = make("them", "standard")
    me = login("me", "startpassword")
    assert me.get(f"{API}/users/").status_code == 403
    assert (
        me.post(
            f"{API}/users/{other.pk}/set-password/", {"new_password": "hijackedpass"}
        ).status_code
        == 403
    )
    assert me.patch(f"{API}/users/{other.pk}/", {"role": "admin"}).status_code == 403


def test_admin_creates_an_owner_login_linked_to_owner_records():
    make("boss", "admin")
    mine = Owner.objects.create(last_name="Mine")
    admin = login("boss", "startpassword")
    created = admin.post(
        f"{API}/users/",
        {
            "username": "aunt",
            "password": "auntpassword",
            "role": "standard",
            "owner_ids": [mine.pk],
        },
        format="json",
    )
    assert created.status_code == 201, created.data
    assert created.data["owner_ids"] == [mine.pk]

    # A record already linked cannot be silently taken over.
    taken = admin.post(
        f"{API}/users/",
        {
            "username": "uncle",
            "password": "unclepassword",
            "role": "standard",
            "owner_ids": [mine.pk],
        },
        format="json",
    )
    assert taken.status_code == 400
    assert not User.objects.filter(username="uncle").exists()

    # Leaving the owner role drops the link.
    changed = admin.patch(f"{API}/users/{created.data['id']}/", {"role": "admin"}, format="json")
    assert changed.status_code == 200
    mine.refresh_from_db()
    assert mine.account is None


def test_the_background_system_account_is_not_manageable():
    make("boss", "admin")
    system = User.objects.create(username="system", role="admin", is_active=False)
    admin = login("boss", "startpassword")
    assert "system" not in [u["username"] for u in admin.get(f"{API}/users/").data["results"]]
    assert admin.patch(f"{API}/users/{system.pk}/", {"is_active": True}).status_code == 404
    assert (
        admin.post(
            f"{API}/users/{system.pk}/set-password/", {"new_password": "takeoverpass"}
        ).status_code
        == 404
    )


def test_a_superuser_made_on_the_command_line_is_an_admin():
    assert User.objects.create_superuser("root", "r@x.io", "rootpassword").role == "admin"


def test_admin_deletes_an_account_that_never_recorded_anything():
    make("boss", "admin")
    target = make("them", "standard")
    record = Owner.objects.create(last_name="Theirs", account=target)
    theirs = login("them", "startpassword")
    assert login("boss", "startpassword").delete(f"{API}/users/{target.pk}/").status_code == 204
    assert not User.objects.filter(pk=target.pk).exists()
    record.refresh_from_db()
    assert record.account is None
    assert theirs.get(f"{API}/auth/me/").status_code == 401


def test_deleting_an_account_with_history_keeps_the_history():
    make("boss", "admin")
    target = make("them", "admin")
    prop = Property.objects.create(
        name="P", owner=Owner.objects.create(last_name="O"), address_line1="1", city="N"
    )
    note = Note.objects.create(property=prop, body="roof", created_by=target)
    theirs = login("them", "startpassword")
    admin = login("boss", "startpassword")

    assert admin.delete(f"{API}/users/{target.pk}/").status_code == 204
    note.refresh_from_db()
    assert note.created_by.username.startswith("them (deleted")
    assert [u["username"] for u in admin.get(f"{API}/users/").data["results"]] == ["boss"]
    assert theirs.get(f"{API}/auth/me/").status_code == 401
    assert login("them", "startpassword").login_status == 401
    # Gone for good: cannot be edited back to life, and the name is free again.
    assert admin.patch(f"{API}/users/{target.pk}/", {"is_active": True}).status_code == 404
    assert (
        admin.post(f"{API}/users/", {"username": "them", "password": "anotherpassword"}).status_code
        == 201
    )


def test_who_cannot_be_deleted():
    boss = make("boss", "admin")
    other = make("them", "standard")
    assert login("boss", "startpassword").delete(f"{API}/users/{boss.pk}/").status_code == 400
    assert login("them", "startpassword").delete(f"{API}/users/{boss.pk}/").status_code == 403
    assert User.objects.filter(pk__in=[boss.pk, other.pk]).count() == 2


def test_there_are_only_two_roles():
    make("boss", "admin")
    admin = login("boss", "startpassword")
    for role in ["manager", "accountant", "agent", "read_only"]:
        response = admin.post(
            f"{API}/users/", {"username": role, "password": "longpassword", "role": role}
        )
        assert response.status_code == 400, role
    created = admin.post(f"{API}/users/", {"username": "plain", "password": "longpassword"})
    assert created.data["role"] == "standard"
