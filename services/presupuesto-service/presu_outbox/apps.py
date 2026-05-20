from django.apps import AppConfig


class PresuOutboxConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "presu_outbox"
    label = "presu_outbox"
    verbose_name = "Outbox transaccional presupuesto-service"
