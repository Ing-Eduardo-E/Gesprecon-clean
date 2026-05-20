from django.apps import AppConfig


class ContCoreConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "cont_core"
    label = "cont_core"
    verbose_name = "Contabilidad — Núcleo"

    def ready(self) -> None:  # noqa: D401
        from . import signals  # noqa: F401
