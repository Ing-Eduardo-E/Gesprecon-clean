from django.apps import AppConfig


class NominaConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'apps.nomina'
    verbose_name = 'Gestión de Nómina'

    def ready(self):
        # Importar signals si se necesitan
        pass
