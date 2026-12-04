from django.db.models.signals import post_delete, post_save
from django.dispatch import receiver

from backend_portafolio_2.revalidation import TAG_EXPERIENCE, request_revalidation

from .models import Experience


@receiver(post_save, sender=Experience, dispatch_uid="experience_revalidate_on_save")
@receiver(post_delete, sender=Experience, dispatch_uid="experience_revalidate_on_delete")
def revalidate_experience(sender, **kwargs):
    request_revalidation(TAG_EXPERIENCE)
