from django.apps import AppConfig


class ConfiguracionConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "apps.configuracion"
    verbose_name = "Configuración"

    def ready(self):
        # Registrar signals (invalidación de caché de responsables)
        from . import signals  # noqa: F401
