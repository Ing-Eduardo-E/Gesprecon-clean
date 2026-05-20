from django.apps import AppConfig


class CommonConfig(AppConfig):
    name = "common"
    label = "common"
    verbose_name = "Common (utilidades del servicio)"
    default_auto_field = "django.db.models.BigAutoField"
