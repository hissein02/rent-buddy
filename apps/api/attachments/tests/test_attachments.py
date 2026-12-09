from datetime import date
from decimal import Decimal

from django.core.files.storage import FileSystemStorage
from django.core.files.uploadedfile import SimpleUploadedFile

import pytest

from attachments.models import Attachment
from billing.models import Payment
from core.tests.test_standard_access import API, world  # noqa: F401  (fixture)

pytestmark = pytest.mark.django_db
URL = f"{API}/attachments/"
PNG = b"\x89PNG\r\n\x1a\nrest"


@pytest.fixture(autouse=True)
def _private_folder(monkeypatch, tmp_path):
    # The field reads its storage once, so point it at a scratch folder directly.
    monkeypatch.setattr(
        Attachment._meta.get_field("file"), "storage", FileSystemStorage(location=tmp_path)
    )


def upload(client, name="contract.pdf", content=b"%PDF-1.4 test", **target):
    return client.post(
        URL, {"file": SimpleUploadedFile(name, content), **target}, format="multipart"
    )


def make_payment(lease):
    return Payment.objects.create(
        lease=lease,
        amount=Decimal("100"),
        currency="XAF",
        payment_date=date.today(),
        created_by=lease.created_by,
    )


def test_a_file_can_be_added_to_a_lease_and_downloaded(world):  # noqa: F811
    lease = world["mine"]["lease"]
    response = upload(world["admin"], lease=lease.pk)
    assert response.status_code == 201, response.data
    assert response.data["name"] == "contract.pdf"
    assert "file" not in response.data
    stored = Attachment.objects.get()
    assert stored.file.name != "contract.pdf"  # kept under an opaque name

    listed = world["admin"].get(URL, {"lease": lease.pk}).data["results"]
    assert [a["id"] for a in listed] == [stored.pk]
    download = world["admin"].get(f"{URL}{stored.pk}/download/")
    assert download.status_code == 200
    assert b"".join(download.streaming_content) == b"%PDF-1.4 test"
    assert "contract.pdf" in download["Content-Disposition"]


def test_a_file_can_be_added_to_a_payment(world):  # noqa: F811
    payment = make_payment(world["mine"]["lease"])
    assert upload(world["admin"], "receipt.png", PNG, payment=payment.pk).status_code == 201


def test_a_file_needs_exactly_one_target(world):  # noqa: F811
    lease = world["mine"]["lease"]
    payment = make_payment(lease)
    assert upload(world["admin"]).status_code == 400
    assert upload(world["admin"], lease=lease.pk, payment=payment.pk).status_code == 400


def test_unsafe_and_oversized_files_are_refused(world, settings):  # noqa: F811
    lease = world["mine"]["lease"].pk
    assert upload(world["admin"], "run.exe", b"x", lease=lease).status_code == 400
    assert upload(world["admin"], "page.html", b"x", lease=lease).status_code == 400
    settings.ATTACHMENT_MAX_BYTES = 5
    assert upload(world["admin"], "big.pdf", b"123456", lease=lease).status_code == 400
    assert Attachment.objects.count() == 0


def test_the_file_is_removed_from_disk_with_its_record(world, tmp_path):  # noqa: F811
    lease = world["mine"]["lease"]
    upload(world["admin"], lease=lease.pk)
    stored = Attachment.objects.get()
    path = tmp_path / stored.file.name
    assert path.exists()
    assert world["admin"].delete(f"{URL}{stored.pk}/").status_code == 204
    assert not path.exists()


def test_deleting_a_payment_removes_its_files(world, tmp_path):  # noqa: F811
    payment = make_payment(world["mine"]["lease"])
    upload(world["admin"], payment=payment.pk)
    path = tmp_path / Attachment.objects.get().file.name
    assert path.exists()
    payment.delete()
    assert Attachment.objects.count() == 0
    assert not path.exists()


def test_an_owner_only_reaches_files_of_their_own_records(world):  # noqa: F811
    relative = world["relative"]
    theirs, mine = world["theirs"]["lease"], world["mine"]["lease"]
    assert upload(relative, lease=mine.pk).status_code == 400
    added = upload(world["admin"], lease=mine.pk)
    own = upload(relative, lease=theirs.pk)
    assert own.status_code == 201

    visible = {a["id"] for a in relative.get(URL).data["results"]}
    assert visible == {own.data["id"]}
    assert relative.get(f"{URL}{added.data['id']}/download/").status_code == 404
    assert relative.delete(f"{URL}{added.data['id']}/").status_code == 404


def test_an_owner_cannot_delete_files_the_admin_added_to_their_lease(world):  # noqa: F811
    theirs = world["theirs"]["lease"]
    added = upload(world["admin"], lease=theirs.pk)
    assert world["relative"].delete(f"{URL}{added.data['id']}/").status_code == 403


def test_files_need_a_signed_in_user():
    from rest_framework.test import APIClient

    assert APIClient().get(URL).status_code == 401


def test_lists_say_which_leases_and_payments_have_files(world):  # noqa: F811
    lease = world["mine"]["lease"]
    payment = make_payment(lease)
    admin = world["admin"]

    def flags():
        leases = {r["id"]: r["has_files"] for r in admin.get(f"{API}/leases/").data["results"]}
        payments = admin.get(f"{API}/reports/payments/").data["results"]
        return leases[lease.pk], payments[0]["has_files"]

    assert flags() == (False, False)
    upload(admin, lease=lease.pk)
    assert flags() == (True, False)
    upload(admin, payment=payment.pk)
    assert flags() == (True, True)


def test_files_can_be_added_to_and_read_from_a_rent_period(world):  # noqa: F811
    from billing.models import Allocation, Invoice

    lease = world["mine"]["lease"]
    invoice = Invoice.objects.create(
        lease=lease,
        period_start=date.today().replace(day=1),
        period_end=date.today().replace(day=28),
        due_date=date.today().replace(day=1),
        currency="XAF",
        total_amount=Decimal("100"),
        created_by=lease.created_by,
    )
    admin = world["admin"]
    # Nothing paid yet: there is no payment to keep the file with.
    assert upload(admin, invoice=invoice.pk).status_code == 400

    payment = make_payment(lease)
    Allocation.objects.create(
        payment=payment, invoice=invoice, amount=Decimal("100"), created_by=lease.created_by
    )
    response = upload(admin, "receipt.pdf", invoice=invoice.pk)
    assert response.status_code == 201, response.data
    assert Attachment.objects.get().payment_id == payment.pk
    listed = admin.get(URL, {"invoice": invoice.pk}).data["results"]
    assert [a["name"] for a in listed] == ["receipt.pdf"]
    # The same file shows on the payment's own screen.
    assert len(admin.get(URL, {"payment": payment.pk}).data["results"]) == 1
    assert admin.get(URL, {"invoice": invoice.pk + 1}).data["results"] == []


@pytest.mark.parametrize("kind", ["tenant", "property", "unit"])
def test_files_can_be_kept_with_tenants_properties_and_units(world, kind):  # noqa: F811
    record = world["mine"][kind]
    assert upload(world["admin"], **{kind: record.pk}).status_code == 201
    listed = world["admin"].get(URL, {kind: record.pk}).data["results"]
    assert len(listed) == 1
    path = {"tenant": "tenants", "property": "properties", "unit": "units"}[kind]
    rows = world["admin"].get(f"{API}/{path}/").data["results"]
    assert [r["has_files"] for r in rows if r["id"] == record.pk] == [True]


def test_owners_cannot_attach_to_records_that_are_not_theirs(world):  # noqa: F811
    for kind in ("tenant", "property", "unit"):
        assert upload(world["relative"], **{kind: world["mine"][kind].pk}).status_code == 400
        assert upload(world["relative"], **{kind: world["theirs"][kind].pk}).status_code == 201


def test_pdfs_and_images_can_be_previewed_other_files_cannot(world):  # noqa: F811
    lease = world["mine"]["lease"].pk
    admin = world["admin"]
    pdf = upload(admin, "plan.pdf", b"%PDF-1.4", lease=lease).data
    sheet = upload(admin, "figures.xlsx", b"PK\x03\x04", lease=lease).data
    assert pdf["previewable"] and not sheet["previewable"]

    shown = admin.get(f"{URL}{pdf['id']}/preview/")
    assert shown.status_code == 200
    assert shown["Content-Type"] == "application/pdf"
    assert shown["Content-Disposition"].startswith("inline")
    assert shown["X-Content-Type-Options"] == "nosniff"
    assert admin.get(f"{URL}{sheet['id']}/preview/").status_code == 400
    # Downloading stays possible for both.
    assert admin.get(f"{URL}{sheet['id']}/download/").status_code == 200


def test_an_owner_cannot_preview_someone_elses_file(world):  # noqa: F811
    added = upload(world["admin"], "a.png", PNG, lease=world["mine"]["lease"].pk)
    assert world["relative"].get(f"{URL}{added.data['id']}/preview/").status_code == 404


def test_the_schedule_marks_periods_whose_payments_have_files(world):  # noqa: F811
    from billing.models import Invoice

    lease = world["mine"]["lease"]
    admin = world["admin"]
    admin.post(
        f"{API}/reports/payment-schedule/mark-paid/",
        {"lease_id": lease.pk, "period_start": str(lease.start_date)},
    )
    invoice = Invoice.objects.get(lease=lease, period_start=lease.start_date)

    def flagged():
        data = admin.get(f"{API}/reports/payment-schedule/?months_back=3").data
        periods = [
            p
            for prop in data["properties"]
            for unit in prop["units"]
            for p in unit["periods"]
            if p["invoice_id"] == invoice.pk
        ]
        return [p["has_files"] for p in periods]

    assert flagged() == [False]
    upload(admin, invoice=invoice.pk)
    assert flagged() == [True]


def test_iphone_photos_are_converted_to_jpeg(world):  # noqa: F811
    import io

    from PIL import Image
    from pillow_heif import register_heif_opener

    register_heif_opener()
    photo = io.BytesIO()
    Image.new("RGB", (16, 16), "red").save(photo, format="HEIF")

    response = upload(
        world["admin"], "IMG_0001.HEIC", photo.getvalue(), lease=world["mine"]["lease"].pk
    )
    assert response.status_code == 201, response.data
    assert response.data["name"] == "IMG_0001.jpg"
    assert response.data["previewable"] is True
    stored = Attachment.objects.get()
    assert Image.open(stored.file).format == "JPEG"


def test_a_broken_heic_file_is_refused(world):  # noqa: F811
    response = upload(world["admin"], "bad.heic", b"not an image", lease=world["mine"]["lease"].pk)
    assert response.status_code == 400
    assert Attachment.objects.count() == 0


@pytest.mark.parametrize(
    "name,content",
    [
        ("fake.pdf", b"<html><script>alert(1)</script></html>"),
        ("fake.png", b"%PDF-1.4"),
        ("fake.jpg", b"not a jpeg"),
        ("fake.webp", b"RIFF1234AVI "),
        ("fake.docx", b"plain text pretending"),
        ("fake.xls", b"PK\x03\x04zip"),
        ("fake.txt", b"binary\x00data"),
    ],
)
def test_a_file_whose_content_does_not_match_its_type_is_refused(world, name, content):  # noqa: F811
    response = upload(world["admin"], name, content, lease=world["mine"]["lease"].pk)
    assert response.status_code == 400
    assert Attachment.objects.count() == 0


@pytest.mark.parametrize(
    "name,content",
    [
        ("a.pdf", b"%PDF-1.7\n..."),
        ("a.png", b"\x89PNG\r\n\x1a\nrest"),
        ("a.jpg", b"\xff\xd8\xff\xe0rest"),
        ("a.webp", b"RIFF\x00\x00\x00\x00WEBPVP8 "),
        ("a.docx", b"PK\x03\x04rest"),
        ("a.xlsx", b"PK\x03\x04rest"),
        ("a.doc", b"\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1rest"),
        ("a.csv", "nom,montant\nÉlise,100\n".encode()),
        ("a.txt", b"hello"),
    ],
)
def test_genuine_files_of_each_accepted_type_are_taken(world, name, content):  # noqa: F811
    response = upload(world["admin"], name, content, lease=world["mine"]["lease"].pk)
    assert response.status_code == 201, response.data
