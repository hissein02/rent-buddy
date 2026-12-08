from django.contrib.auth.models import AbstractUser, UserManager
from django.db import models


class Role(models.TextChoices):
    ADMIN = "admin", "Admin"
    # Manages only the properties of the owner records linked to the account.
    OWNER = "owner", "Property Owner"


class AppUserManager(UserManager):
    def create_superuser(self, username, email=None, password=None, **extra):
        # Otherwise `createsuperuser` yields a read-only account in the app.
        extra.setdefault("role", Role.ADMIN)
        return super().create_superuser(username, email, password, **extra)


class User(AbstractUser):
    objects = AppUserManager()

    role = models.CharField(
        max_length=20,
        choices=Role.choices,
        default=Role.OWNER,
    )
    # Set when an account with history is deleted: the row stays so records
    # still show who made them, but it can never be used or edited again.
    deleted_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = "core_user"

    def __str__(self):
        full = self.get_full_name()
        return f"{full} ({self.username})" if full else self.username
