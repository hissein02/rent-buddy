from django.db import models


class CompanyInfo(models.Model):
    """The organisation's name and logo. There is only ever one row."""

    display_name = models.CharField(
        max_length=100, default="Rent Buddy", help_text="Shown in the sidebar and browser title"
    )
    logo = models.FileField(
        upload_to="company/",
        blank=True,
        default="",
        help_text="PNG, JPG, WEBP or SVG, 2 MB at most.",
    )
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "Company Info"
        verbose_name_plural = "Company Info"

    def __str__(self):
        return "Company Info"

    def save(self, *args, **kwargs):
        self.pk = 1
        old = CompanyInfo.objects.filter(pk=1).first()
        if old and old.logo and self.logo and old.logo.name != self.logo.name:
            old.logo.delete(save=False)
        super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):
        pass  # the single row stays

    @classmethod
    def load(cls):
        return cls.objects.get_or_create(pk=1)[0]
