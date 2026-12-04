from django.db.models.signals import post_delete, post_save
from django.dispatch import receiver

from backend_portafolio_2.revalidation import TAG_PROJECTS, request_revalidation

from .models import Projects


@receiver(post_save, sender=Projects, dispatch_uid="projects_revalidate_on_save")
@receiver(post_delete, sender=Projects, dispatch_uid="projects_revalidate_on_delete")
def revalidate_projects(sender, **kwargs):
    request_revalidation(TAG_PROJECTS)
