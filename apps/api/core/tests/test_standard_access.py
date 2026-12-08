"""A standard account manages the records of its owners and nothing else."""

from datetime import date
from decimal import Decimal

from rest_framework.test import APIClient

import pytest
from dateutil.relativedelta import relativedelta
from rest_framework_simplejwt.tokens import RefreshToken

from billing.models import Invoice, InvoiceStatus, Payment, PaymentStatus
from core.models import User
from notes.models import Note
from portfolio.models import Owner, Property, Unit
from tenants.models import Lease, LeaseStatus, Tenant

pytestmark = pytest.mark.django_db
API = "/api/v1"


def client_for(user):
    # A real token: force_authenticate would skip the owner check.
    client = APIClient()
    client.credentials(HTTP_AUTHORIZATION=f"Bearer {RefreshToken.for_user(user).access_token}")
    return client


def make_side(tag, account=None):
    owner = Owner.objects.create(last_name=tag, account=account)
    prop = Property.objects.create(name=f"{tag} house", owner=owner, address_line1="1", city="N")
    unit = Unit.objects.create(building=prop, name="A")
    tenant = Tenant.objects.create(last_name=f"{tag} tenant")
    staff = User.objects.get_or_create(username="boss", defaults={"role": "admin"})[0]
    lease = Lease.objects.create(
        unit=unit,
        tenant=tenant,
        status=LeaseStatus.ACTIVE,
        created_by=staff,
        start_date=date.today().replace(day=1) - relativedelta(months=1),
        rent_unit_price=Decimal("1000"),
    )
    return {"owner": owner, "property": prop, "unit": unit, "tenant": tenant, "lease": lease}


@pytest.fixture
def world():
    relative = User.objects.create_user(username="cousin", password="x", role="standard")
    mine = make_side("Mine")
    theirs = make_side("Cousin", account=relative)
    admin = User.objects.get(username="boss")
    return {
        "mine": mine,
        "theirs": theirs,
        "admin": client_for(admin),
        "relative": client_for(relative),
        "relative_user": relative,
    }


def ids(response):
    return {row["id"] for row in response.data["results"]}


@pytest.mark.parametrize(
    "path,key",
    [
        ("owners", "owner"),
        ("properties", "property"),
        ("units", "unit"),
        ("tenants", "tenant"),
        ("leases", "lease"),
    ],
)
def test_lists_and_details_are_limited_to_own_records(world, path, key):
    client = world["relative"]
    assert ids(client.get(f"{API}/{path}/")) == {world["theirs"][key].pk}
    assert client.get(f"{API}/{path}/{world['mine'][key].pk}/").status_code == 404
    assert client.delete(f"{API}/{path}/{world['mine'][key].pk}/").status_code in (403, 404)


def test_cannot_attach_records_to_someone_else(world):
    client, mine, theirs = world["relative"], world["mine"], world["theirs"]
    assert (
        client.patch(
            f"{API}/properties/{theirs['property'].pk}/", {"owner": mine["owner"].pk}
        ).status_code
        == 400
    )
    assert (
        client.post(f"{API}/units/", {"building": mine["property"].pk, "name": "Z"}).status_code
        == 400
    )
    assert (
        client.patch(f"{API}/leases/{theirs['lease'].pk}/", {"unit": mine["unit"].pk}).status_code
        == 400
    )
    assert (
        client.patch(
            f"{API}/leases/{theirs['lease'].pk}/", {"tenant": mine["tenant"].pk}
        ).status_code
        == 400
    )
    assert (
        client.post(f"{API}/notes/", {"property": mine["property"].pk, "body": "x"}).status_code
        == 400
    )


def test_can_manage_own_records(world):
    client, theirs = world["relative"], world["theirs"]
    created = client.post(f"{API}/tenants/", {"last_name": "Newcomer", "email": "n@example.com"})
    assert created.status_code == 201, created.data
    assert created.data["id"] in ids(client.get(f"{API}/tenants/"))
    assert (
        client.post(f"{API}/units/", {"building": theirs["property"].pk, "name": "B"}).status_code
        == 201
    )
    ended = client.post(
        f"{API}/leases/{theirs['lease'].pk}/terminate/",
        {"reason": "moved", "termination_date": str(date.today())},
    )
    assert ended.status_code == 200


def test_shared_tenant_is_read_only_for_the_relative(world):
    shared = world["theirs"]["tenant"]
    Lease.objects.filter(pk=world["mine"]["lease"].pk).update(tenant=shared)
    response = world["relative"].patch(f"{API}/tenants/{shared.pk}/", {"phone": "1"})
    assert response.status_code == 403


def test_every_other_endpoint_refuses_owner_accounts(world):
    for path in [
        "users/",
        "users/1/",
        "users/1/set-password/",
        "settings/company/",
        "settings/company/logo/",
    ]:
        assert world["relative"].get(f"{API}/{path}").status_code == 403, path
    access = world["relative"].post(
        f"{API}/owners/{world['theirs']['owner'].pk}/access/",
        {"username": "friend", "password": "longpassword"},
    )
    assert access.status_code == 403


def test_schedule_and_dashboard_only_show_own_properties(world):
    schedule = world["relative"].get(f"{API}/reports/payment-schedule/")
    assert [p["id"] for p in schedule.data["properties"]] == [world["theirs"]["property"].pk]
    dash = world["relative"].get(f"{API}/reports/dashboard/")
    assert {row["property"] for row in dash.data["overdue"]} == {"Cousin house"}
    assert dash.data["total_units"] == 1


def test_mark_paid_then_undo(world):
    lease = world["theirs"]["lease"]
    body = {"lease_id": lease.pk, "period_start": str(lease.start_date)}
    paid = world["relative"].post(f"{API}/reports/payment-schedule/mark-paid/", body)
    assert paid.status_code == 200, paid.data
    invoice = Invoice.objects.get(pk=paid.data["invoice_id"])
    assert invoice.status == InvoiceStatus.PAID
    again = world["relative"].post(f"{API}/reports/payment-schedule/mark-paid/", body)
    assert again.status_code == 400

    undone = world["relative"].post(
        f"{API}/reports/payment-schedule/undo/", {"invoice_id": invoice.pk}
    )
    assert undone.status_code == 200, undone.data
    invoice.refresh_from_db()
    assert (invoice.status, invoice.paid_amount) == (InvoiceStatus.ISSUED, 0)
    assert Payment.objects.get().status == PaymentStatus.VOID


def test_partial_payment_and_invalid_period(world):
    lease = world["theirs"]["lease"]
    url = f"{API}/reports/payment-schedule/mark-paid/"
    body = {"lease_id": lease.pk, "period_start": str(lease.start_date), "amount": "400"}
    paid = world["admin"].post(url, body)
    assert Invoice.objects.get(pk=paid.data["invoice_id"]).status == InvoiceStatus.PARTIALLY_PAID
    wrong = {"lease_id": lease.pk, "period_start": str(lease.start_date + relativedelta(days=3))}
    assert world["admin"].post(url, wrong).status_code == 400


def test_paying_in_advance_leaves_no_gap(world):
    lease = world["theirs"]["lease"]
    ahead = lease.start_date + relativedelta(months=4)
    response = world["admin"].post(
        f"{API}/reports/payment-schedule/mark-paid/",
        {"lease_id": lease.pk, "period_start": str(ahead)},
    )
    assert response.status_code == 200, response.data
    starts = sorted(Invoice.objects.filter(lease=lease).values_list("period_start", flat=True))
    assert starts == [lease.start_date + relativedelta(months=n) for n in range(5)]


def test_cannot_mark_someone_elses_rent(world):
    lease = world["mine"]["lease"]
    response = world["relative"].post(
        f"{API}/reports/payment-schedule/mark-paid/",
        {"lease_id": lease.pk, "period_start": str(lease.start_date)},
    )
    assert response.status_code == 404
    assert not Payment.objects.exists()


def test_notes_are_private_unless_shared(world):
    admin, relative, theirs = world["admin"], world["relative"], world["theirs"]
    private = admin.post(f"{API}/notes/", {"property": theirs["property"].pk, "body": "secret"})
    shared = admin.post(
        f"{API}/notes/",
        {"lease": theirs["lease"].pk, "body": "roof", "shared_with_owner": True},
    )
    own = relative.post(f"{API}/notes/", {"property": theirs["property"].pk, "body": "leak"})
    assert (private.status_code, shared.status_code, own.status_code) == (201, 201, 201)

    assert ids(relative.get(f"{API}/notes/")) == {shared.data["id"], own.data["id"]}
    assert ids(admin.get(f"{API}/notes/")) == {
        private.data["id"],
        shared.data["id"],
        own.data["id"],
    }
    assert relative.delete(f"{API}/notes/{shared.data['id']}/").status_code == 403
    assert relative.get(f"{API}/notes/{private.data['id']}/").status_code == 404
    assert relative.delete(f"{API}/notes/{own.data['id']}/").status_code == 204
    assert Note.objects.count() == 2


def test_note_needs_exactly_one_target(world):
    theirs = world["theirs"]
    both = {"property": theirs["property"].pk, "lease": theirs["lease"].pk, "body": "x"}
    assert world["admin"].post(f"{API}/notes/", both).status_code == 400
    assert world["admin"].post(f"{API}/notes/", {"body": "x"}).status_code == 400


def test_admin_grants_and_revokes_access(world):
    owner = world["mine"]["owner"]
    url = f"{API}/owners/{owner.pk}/access/"
    granted = world["admin"].post(url, {"username": "aunt", "password": "longpassword"})
    assert granted.data["account_username"] == "aunt"
    assert (
        world["admin"].post(url, {"username": "boss", "password": "longpassword"}).status_code
        == 400
    )

    token = client_for(User.objects.get(username="aunt"))
    assert token.get(f"{API}/properties/").status_code == 200
    assert world["admin"].delete(url).status_code == 204
    assert token.get(f"{API}/properties/").status_code == 401


@pytest.mark.parametrize("action", ["activate", "terminate", "renew"])
def test_cannot_act_on_someone_elses_lease(world, action):
    lease = world["mine"]["lease"]
    response = world["relative"].post(
        f"{API}/leases/{lease.pk}/{action}/",
        {"reason": "x", "termination_date": str(date.today())},
    )
    assert response.status_code == 404


def test_yearly_rent_covers_january_to_december_of_own_rent(world):
    lease = world["theirs"]["lease"]
    Lease.objects.filter(pk=lease.pk).update(start_date=date(date.today().year - 1, 11, 1))
    lease.refresh_from_db()
    relative = world["relative"]
    relative.get(f"{API}/reports/dashboard/")  # records what has fallen due
    world["admin"].post(
        f"{API}/reports/payment-schedule/mark-paid/",
        {"lease_id": lease.pk, "period_start": str(lease.start_date)},
    )
    this_year, before = date.today().year, date.today().year - 1

    last = relative.get(f"{API}/reports/yearly/?year={before}").data
    assert (last["year"], last["first_year"], last["last_year"]) == (before, before, this_year + 1)
    series = last["series"][0]
    assert [m["month"] for m in series["months"]] == [f"{before}-{n:02d}" for n in range(1, 13)]
    # November and December of one lease; the other owner's rent is not counted.
    assert (Decimal(series["expected"]), Decimal(series["collected"])) == (2000, 1000)

    now = relative.get(f"{API}/reports/yearly/").data
    assert now["year"] == this_year
    # The whole year as the schedule has it, including months still to come.
    assert Decimal(now["series"][0]["expected"]) == 12000


def test_yearly_rent_stays_within_the_years_with_data(world):
    admin = world["admin"]
    year = date.today().year
    assert admin.get(f"{API}/reports/yearly/?year=1990").data["year"] == year
    # Open-ended leases have rent scheduled next year, and no further is offered.
    assert admin.get(f"{API}/reports/yearly/?year=2999").data["year"] == year + 1
    assert admin.get(f"{API}/reports/yearly/?year=abc").status_code == 400


def test_what_is_due_matches_the_schedule(world):
    admin = world["admin"]
    year = date.today().year
    # Starts next year, billed every six months: nothing is recorded for it yet.
    Lease.objects.filter(pk=world["mine"]["lease"].pk).update(
        start_date=date(year + 1, 1, 1), billing_interval_months=6
    )
    data = admin.get(f"{API}/reports/yearly/?year={year + 1}").data
    months = [Decimal(m["expected"]) for m in data["series"][0]["months"]]
    assert months[0] == 7000 and months[6] == 7000  # 6000 for the half year + 1000 monthly
    assert months[1] == 1000
    assert Decimal(data["series"][0]["collected"]) == 0

    back = date.today().month - 1
    schedule = admin.get(
        f"{API}/reports/payment-schedule/?months_back={back - 12}&months={24 - back}"
    ).data
    in_schedule = sum(
        Decimal(p["amount"])
        for prop in schedule["properties"]
        for unit in prop["units"]
        for p in unit["periods"]
        if p["amount"] and p["month"].startswith(str(year + 1))
    )
    assert Decimal(data["series"][0]["expected"]) == in_schedule


def test_this_months_due_includes_rent_starting_later_in_the_month(world):
    today = date.today()
    later = today + relativedelta(days=1)
    if later.month != today.month:
        pytest.skip("no later day this month")
    Lease.objects.filter(pk=world["mine"]["lease"].pk).update(start_date=later)
    Invoice.objects.all().delete()
    data = world["admin"].get(f"{API}/reports/dashboard/").data
    assert Decimal(data["expected_this_month"][0]["amount"]) == 2000


def test_removed_features_are_gone(world):
    for path in [
        "invoices/",
        "payments/",
        "allocations/",
        "deposits/",
        "notifications/",
        "audit-logs/",
        "settings/email/",
        "settings/tasks/",
        "settings/signatories/",
        "reports/arrears/",
        "reports/export/invoices/",
        f"leases/{world['mine']['lease'].pk}/renew/",
    ]:
        assert world["admin"].get(f"{API}/{path}").status_code == 404, path


def test_a_standard_account_can_add_an_owner_and_keeps_it(world):
    relative = world["relative"]
    made = relative.post(f"{API}/owners/", {"last_name": "Auntie"})
    assert made.status_code == 201, made.data
    owner = Owner.objects.get(pk=made.data["id"])
    assert owner.account == world["relative_user"]
    assert owner.pk in ids(relative.get(f"{API}/owners/"))
    # It is theirs to use straight away, but only an admin removes owners.
    prop = {"name": "Her house", "owner": owner.pk, "address_line1": "1", "city": "N"}
    assert relative.post(f"{API}/properties/", prop).status_code == 201
    assert relative.delete(f"{API}/owners/{owner.pk}/").status_code == 403


def test_a_standard_account_cannot_hand_a_new_owner_to_someone_else(world):
    admin = User.objects.get(username="boss")
    made = world["relative"].post(f"{API}/owners/", {"last_name": "X", "account": admin.pk})
    assert Owner.objects.get(pk=made.data["id"]).account == world["relative_user"]


def test_owners_added_by_an_admin_are_not_linked_to_anyone(world):
    made = world["admin"].post(f"{API}/owners/", {"last_name": "Plain"})
    assert Owner.objects.get(pk=made.data["id"]).account is None
