"""
Configuración de la aplicación Django para el módulo de contratación
"""
from django.apps import AppConfig


class ContratacionConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'apps.contratacion'
    verbose_name = 'Contratación'

    def ready(self):
        """
        Inicialización del módulo de contratación.
        Importa señales para integración con Presupuestal (adición → RP adicional).
        """
        from .infrastructure import signals  # noqa: F401
