from django.db.models.signals import post_delete
from django.dispatch import receiver

from .models import Attachment


@receiver(post_delete, sender=Attachment)
def remove_stored_file(sender, instance, **kwargs):
    """Also fires when a lease or payment takes its attachments with it."""
    instance.file.delete(save=False)
