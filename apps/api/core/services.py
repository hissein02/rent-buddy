from django.db import connection, models, transaction
from django.utils import timezone

from .models import SYSTEM_USERNAME, User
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


def system_user() -> User:
    """The author of records no person made, such as demo data. Cannot sign in."""
    user = User.objects.filter(username=SYSTEM_USERNAME).first()
    if user is None:
        user = User(username=SYSTEM_USERNAME, is_active=False)
        user.set_unusable_password()
        user.save()
    return user


def setup_needed() -> bool:
    """True until the first account exists. Deactivated accounts count too, so
    setup can never reopen on a running installation."""
    return not User.objects.exclude(username=SYSTEM_USERNAME).exists()


@transaction.atomic
def create_first_admin(**details) -> User:
    # Two people submitting at once must not both get an admin account.
    with connection.cursor() as cursor:
        cursor.execute("SELECT pg_advisory_xact_lock(%s)", [727_001])
    if not setup_needed():
        raise PermissionError("Setup has already been completed.")
    return User.objects.create_superuser(**details)
