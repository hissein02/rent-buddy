from datetime import date
from decimal import Decimal

import pytest

from audit.models import AuditAction, AuditLog
from billing.models import Invoice, InvoiceStatus, Payment
from core.tests.test_standard_access import API, world  # noqa: F401  (fixture)

pytestmark = pytest.mark.django_db
URL = f"{API}/reports/payments/"


def pay(world, side="theirs", **extra):  # noqa: F811
    lease = world[side]["lease"]
    response = world["admin"].post(
        f"{API}/reports/payment-schedule/mark-paid/",
        {"lease_id": lease.pk, "period_start": str(lease.start_date), **extra},
    )
    assert response.status_code == 200, response.data
    invoice = Invoice.objects.get(pk=response.data["invoice_id"])
    return Payment.objects.get(allocations__invoice=invoice), invoice


def test_the_list_says_who_paid_what_for_which_month(world):  # noqa: F811
    payment, invoice = pay(world)
    row = world["admin"].get(URL).data["results"][0]
    assert row["id"] == payment.pk
    assert (row["tenant"], row["property"], row["unit"]) == ("Cousin tenant", "Cousin house", "A")
    assert row["periods"] == [{"start": str(invoice.period_start), "end": str(invoice.period_end)}]
    assert Decimal(row["max_amount"]) == invoice.total_amount


def test_owners_only_reach_their_own_payments(world):  # noqa: F811
    mine, _ = pay(world, "mine")
    theirs, _ = pay(world, "theirs")
    relative = world["relative"]
    assert [r["id"] for r in relative.get(URL).data["results"]] == [theirs.pk]
    assert relative.patch(f"{URL}{mine.pk}/", {"amount": "1"}).status_code == 404
    assert relative.delete(f"{URL}{mine.pk}/").status_code == 404
    assert relative.patch(f"{URL}{theirs.pk}/", {"payment_method": "check"}).status_code == 200


def test_editing_the_amount_updates_what_is_owed(world):  # noqa: F811
    payment, invoice = pay(world)
    body = {"amount": "400", "payment_date": "2026-01-15", "payment_method": "bank_transfer"}
    response = world["admin"].patch(f"{URL}{payment.pk}/", body)
    assert response.status_code == 200, response.data
    payment.refresh_from_db()
    invoice.refresh_from_db()
    assert (payment.amount, payment.payment_date, payment.payment_method) == (
        Decimal("400"),
        date(2026, 1, 15),
        "bank_transfer",
    )
    assert (invoice.paid_amount, invoice.status) == (Decimal("400"), InvoiceStatus.PARTIALLY_PAID)
    # And back up to the full rent.
    world["admin"].patch(f"{URL}{payment.pk}/", {"amount": "1000"})
    invoice.refresh_from_db()
    assert invoice.status == InvoiceStatus.PAID
    entry = (
        AuditLog.objects.filter(action=AuditAction.UPDATE, object_type="Payment")
        .order_by("pk")
        .last()
    )
    assert entry.snapshot_json["amount"] == "400.00"


@pytest.mark.parametrize("amount", ["1001", "0", "-5"])
def test_an_amount_that_makes_no_sense_changes_nothing(world, amount):  # noqa: F811
    payment, invoice = pay(world)
    assert world["admin"].patch(f"{URL}{payment.pk}/", {"amount": amount}).status_code == 400
    payment.refresh_from_db()
    invoice.refresh_from_db()
    assert (payment.amount, invoice.paid_amount) == (Decimal("1000"), Decimal("1000"))


def test_two_part_payments_cannot_exceed_the_rent(world):  # noqa: F811
    first, invoice = pay(world, amount="600")
    lease = world["theirs"]["lease"]
    world["admin"].post(
        f"{API}/reports/payment-schedule/mark-paid/",
        {"lease_id": lease.pk, "period_start": str(lease.start_date), "amount": "300"},
    )
    assert world["admin"].patch(f"{URL}{first.pk}/", {"amount": "800"}).status_code == 400
    assert world["admin"].patch(f"{URL}{first.pk}/", {"amount": "700"}).status_code == 200
    invoice.refresh_from_db()
    assert invoice.status == InvoiceStatus.PAID


def test_deleting_a_payment_makes_the_month_owed_again(world):  # noqa: F811
    payment, invoice = pay(world)
    assert world["admin"].delete(f"{URL}{payment.pk}/").status_code == 204
    assert not Payment.objects.exists()
    invoice.refresh_from_db()
    assert (invoice.paid_amount, invoice.status) == (0, InvoiceStatus.ISSUED)
    assert AuditLog.objects.filter(action=AuditAction.HARD_DELETE, object_type="Payment").exists()


def test_undone_payments_are_not_listed(world):  # noqa: F811
    _payment, invoice = pay(world)
    world["admin"].post(f"{API}/reports/payment-schedule/undo/", {"invoice_id": invoice.pk})
    assert world["admin"].get(URL).data["results"] == []


def test_nothing_can_be_created_here(world):  # noqa: F811
    assert world["admin"].post(URL, {"amount": "1"}).status_code == 405


def test_a_note_can_be_added_when_recording(world):  # noqa: F811
    payment, _ = pay(world, notes="Paid by his aunt")
    assert payment.notes == "Paid by his aunt"
    assert world["admin"].get(URL).data["results"][0]["notes"] == "Paid by his aunt"


def test_the_note_is_optional(world):  # noqa: F811
    payment, _ = pay(world)
    assert payment.notes == ""


def test_schedule_has_one_row_per_unit_with_an_entry_per_lease(admin_client):
    from datetime import timedelta

    from portfolio.tests.factories import UnitFactory
    from tenants.models import LeaseStatus
    from tenants.tests.factories import LeaseFactory

    month_start = date.today().replace(day=1)
    unit = UnitFactory()
    old = LeaseFactory(
        unit=unit,
        status=LeaseStatus.ACTIVE,
        start_date=month_start - timedelta(days=60),
        end_date=month_start + timedelta(days=9),
    )
    new = LeaseFactory(
        unit=unit,
        status=LeaseStatus.ACTIVE,
        start_date=month_start + timedelta(days=10),
        end_date=None,
    )
    data = admin_client.get(f"{API}/reports/payment-schedule/").data
    units = [u for prop in data["properties"] for u in prop["units"]]
    assert [u["unit_id"] for u in units] == [unit.pk]
    this_month = month_start.strftime("%Y-%m")
    assert {p["lease_id"] for p in units[0]["periods"] if p["month"] == this_month} == {
        old.pk,
        new.pk,
    }


def test_schedule_can_be_limited_to_one_owner(admin_client):
    from tenants.models import LeaseStatus
    from tenants.tests.factories import LeaseFactory

    mine = LeaseFactory(status=LeaseStatus.ACTIVE, start_date=date.today().replace(day=1))
    LeaseFactory(status=LeaseStatus.ACTIVE, start_date=date.today().replace(day=1))
    owner = mine.unit.building.owner_id
    everyone = admin_client.get(f"{API}/reports/payment-schedule/").data
    only = admin_client.get(f"{API}/reports/payment-schedule/?owner={owner}").data
    assert len(everyone["properties"]) == 2
    assert [p["id"] for p in only["properties"]] == [mine.unit.building_id]


def test_the_overview_can_be_limited_to_some_units(admin_client):
    from tenants.models import LeaseStatus
    from tenants.tests.factories import LeaseFactory

    first_of_month = date.today().replace(day=1)
    one = LeaseFactory(status=LeaseStatus.ACTIVE, start_date=first_of_month)
    two = LeaseFactory(status=LeaseStatus.ACTIVE, start_date=first_of_month)
    url = f"{API}/reports/dashboard/"

    everything = admin_client.get(url).data
    assert everything["total_units"] == 2

    only_one = admin_client.get(url, {"units": str(one.unit_id)}).data
    assert only_one["total_units"] == 1
    assert [row["lease_id"] for row in only_one["overdue"]] in ([], [one.pk])
    both = admin_client.get(url, {"units": f"{one.unit_id},{two.unit_id}"}).data
    assert both["total_units"] == 2

    nothing = admin_client.get(url, {"units": ""}).data
    assert nothing["total_units"] == 0
    assert nothing["collected_this_month"] == [] and nothing["overdue"] == []

    # The yearly chart follows the same filter.
    year = admin_client.get(f"{API}/reports/yearly/", {"units": ""}).data
    assert all(Decimal(s["expected"]) == 0 for s in year["series"])
    full = admin_client.get(f"{API}/reports/yearly/").data
    assert any(Decimal(s["expected"]) > 0 for s in full["series"])
    assert admin_client.get(url, {"units": "abc"}).status_code == 400
