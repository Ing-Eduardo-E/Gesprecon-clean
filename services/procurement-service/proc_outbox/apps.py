from django.apps import AppConfig


class ProcOutboxConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "proc_outbox"
    label = "proc_outbox"
