from django.contrib.auth.models import AbstractUser, UserManager
from django.db import models


class Role(models.TextChoices):
    ADMIN = "admin", "Admin"
    # Reaches only the properties of the owners (portfolio.Owner) linked to the account.
    STANDARD = "standard", "Standard"


class Language(models.TextChoices):
    ENGLISH = "en", "English"
    FRENCH = "fr", "Français"


class Theme(models.TextChoices):
    LIGHT = "light", "Light"
    DARK = "dark", "Dark"
    SYSTEM = "system", "Same as device"


class StartPage(models.TextChoices):
    SCHEDULE = "schedule", "Schedule"
    DASHBOARD = "dashboard", "Overview"


class NumberFormat(models.TextChoices):
    US = "us", "United States (1,234,567.89)"
    FRENCH = "fr", "French (1 234 567,89)"


def format_number(amount, number_format: str) -> str:
    """An amount as this person reads it; cents only when there are any."""
    text = f"{amount:,.2f}".removesuffix(".00")
    if number_format == NumberFormat.FRENCH:
        text = text.translate(str.maketrans({",": "\u202f", ".": ","}))
    return text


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
        default=Role.STANDARD,
    )
    # Interface preferences, so they follow the account across devices.
    # A blank language means "whatever the sign-in page was set to".
    language = models.CharField(max_length=2, choices=Language.choices, blank=True, default="")
    theme = models.CharField(max_length=6, choices=Theme.choices, default=Theme.LIGHT)
    start_page = models.CharField(
        max_length=10, choices=StartPage.choices, default=StartPage.SCHEDULE
    )
    number_format = models.CharField(
        max_length=2, choices=NumberFormat.choices, default=NumberFormat.US
    )
    # Set when an account with history is deleted: the row stays so records
    # still show who made them, but it can never be used or edited again.
    deleted_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = "core_user"

    def __str__(self):
        full = self.get_full_name()
        return f"{full} ({self.username})" if full else self.username
