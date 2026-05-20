from django.apps import AppConfig


class UserReadmodelConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "user_readmodel"
    label = "user_readmodel"
    verbose_name = "Read-model de usuarios (proyección de core.user.*)"
