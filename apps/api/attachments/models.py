import os
import uuid

from django.conf import settings
from django.core.files.storage import FileSystemStorage
from django.db import models


def private_storage():
    """Kept outside MEDIA_ROOT, which the web server hands out to anyone."""
    return FileSystemStorage(location=settings.PRIVATE_FILES_ROOT)


def stored_name(instance, filename):
    # The original name is kept in `name`; on disk it is only an opaque id.
    return f"attachments/{uuid.uuid4().hex}{os.path.splitext(filename)[1].lower()}"


# What a file can be kept with. Exactly one per file.
TARGETS = ("lease", "payment", "tenant", "property", "unit")
PREVIEWABLE = {"pdf", "png", "jpg", "jpeg", "webp"}


def is_previewable(name: str) -> bool:
    """Documents and pictures a browser can show; everything else is download-only."""
    return os.path.splitext(name)[1].lower().lstrip(".") in PREVIEWABLE


class Attachment(models.Model):
    """A file kept with a lease, payment, tenant, property or unit."""

    lease = models.ForeignKey(
        "tenants.Lease", null=True, blank=True, on_delete=models.CASCADE, related_name="attachments"
    )
    payment = models.ForeignKey(
        "billing.Payment",
        null=True,
        blank=True,
        on_delete=models.CASCADE,
        related_name="attachments",
    )
    tenant = models.ForeignKey(
        "tenants.Tenant",
        null=True,
        blank=True,
        on_delete=models.CASCADE,
        related_name="attachments",
    )
    property = models.ForeignKey(
        "portfolio.Property",
        null=True,
        blank=True,
        on_delete=models.CASCADE,
        related_name="attachments",
    )
    unit = models.ForeignKey(
        "portfolio.Unit",
        null=True,
        blank=True,
        on_delete=models.CASCADE,
        related_name="attachments",
    )
    file = models.FileField(upload_to=stored_name, storage=private_storage)
    name = models.CharField(max_length=255)
    size = models.PositiveIntegerField()
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="attachments"
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]
        constraints = [
            models.CheckConstraint(
                name="attachment_has_exactly_one_target",
                condition=models.Q(
                    *[
                        models.Q(
                            **{f"{one}__isnull": False},
                            **{f"{other}__isnull": True for other in TARGETS if other != one},
                        )
                        for one in TARGETS
                    ],
                    _connector=models.Q.OR,
                ),
            )
        ]

    def __str__(self):
        return self.name
