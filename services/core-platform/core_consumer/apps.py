from django.apps import AppConfig


class CoreConsumerConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "core_consumer"
    label = "core_consumer"
    verbose_name = "Consumidor de eventos cross-servicio (core)"
