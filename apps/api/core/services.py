from django.db import models, transaction
from django.utils import timezone

from .sessions import end_sessions


def _has_history(user) -> bool:
    """Has this account recorded anything that must stay attributable?"""
    from audit.models import AuditLog

    return AuditLog.objects.filter(actor=user).exists() or any(
        rel.related_model.objects.filter(**{rel.field.name: user}).exists()
        for rel in user._meta.related_objects
        if getattr(rel, "on_delete", None) is models.PROTECT
    )


@transaction.atomic
def delete_account(user) -> None:
    end_sessions(user)
    if not _has_history(user):
        user.delete()
        return
    user.owner_records.update(account=None)
    user.username = f"{user.username[:120]} (deleted {user.pk})"
    user.email = ""
    user.is_active = False
    user.deleted_at = timezone.now()
    user.set_unusable_password()
    user.save()
