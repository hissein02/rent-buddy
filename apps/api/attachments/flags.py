"""Telling lists which records have files, without a query per row."""

from django.db.models import Exists, OuterRef

from .models import Attachment


def annotate_files(queryset, target: str):
    """Add `with_files` to a queryset of the records files are kept with.

    `target` is the Attachment field pointing at them: "lease", "payment", ...
    """
    return queryset.annotate(
        with_files=Exists(Attachment.objects.filter(**{target: OuterRef("pk")}))
    )


def has_files(record) -> bool:
    """The annotated answer when there is one, otherwise ask (a record just saved)."""
    flag = getattr(record, "with_files", None)
    return record.attachments.exists() if flag is None else flag
