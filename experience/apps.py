from django.apps import AppConfig


class ExperienceConfig(AppConfig):
    name = 'experience'

    def ready(self):
        from . import signals  # noqa: F401
