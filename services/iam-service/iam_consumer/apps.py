from django.apps import AppConfig


class IamConsumerConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "iam_consumer"
    label = "iam_consumer"
    verbose_name = "Consumidor de eventos cross-servicio (iam)"
