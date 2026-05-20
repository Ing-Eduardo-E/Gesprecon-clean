from django.apps import AppConfig


class IamOutboxConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "iam_outbox"
    label = "iam_outbox"
    verbose_name = "Outbox transaccional iam-service"
