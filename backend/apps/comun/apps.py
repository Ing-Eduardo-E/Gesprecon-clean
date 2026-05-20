from django.apps import AppConfig


class ComunConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'apps.comun'
    verbose_name = 'Modelos Comunes'

    def ready(self):
        """
        Importar signals cuando la app está lista.
        Esto asegura que los signals se registren correctamente.
        """
        import apps.comun.signals  # noqa
