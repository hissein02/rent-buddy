from django.conf import settings
from django.db import models
from django.utils import timezone


class NoteCategory(models.TextChoices):
    GENERAL = "general", "General"
    MAINTENANCE = "maintenance", "Maintenance"
    CONTRACT = "contract", "Contract"


class Note(models.Model):
    """A dated entry on a property or on a lease (exactly one of the two)."""

    property = models.ForeignKey(
        "portfolio.Property",
        null=True,
        blank=True,
        on_delete=models.CASCADE,
        related_name="dated_notes",
    )
    lease = models.ForeignKey(
        "tenants.Lease",
        null=True,
        blank=True,
        on_delete=models.CASCADE,
        related_name="dated_notes",
    )
    date = models.DateField(default=timezone.localdate)
    category = models.CharField(
        max_length=20, choices=NoteCategory.choices, default=NoteCategory.GENERAL
    )
    body = models.TextField()
    shared_with_owner = models.BooleanField(default=False)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="dated_notes"
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-date", "-created_at"]
        constraints = [
            models.CheckConstraint(
                name="note_on_property_xor_lease",
                condition=models.Q(property__isnull=False, lease__isnull=True)
                | models.Q(property__isnull=True, lease__isnull=False),
            )
        ]

    def __str__(self):
        return f"{self.date} {self.get_category_display()}: {self.body[:40]}"
