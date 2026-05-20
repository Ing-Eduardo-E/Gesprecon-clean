"""
Configuración de la aplicación Centros de Costos

Módulo para gestión de centros de costos y distribución presupuestal
para entidades públicas colombianas.
"""
from django.apps import AppConfig


class CentrosCostosConfig(AppConfig):
    """Configuración del módulo de Centros de Costos"""
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'apps.centros_costos'
    verbose_name = 'Centros de Costos'

    def ready(self):
        """
        Código a ejecutar cuando la aplicación esté lista

        Se pueden importar signals u otras inicializaciones necesarias.
        """
        # Importar signals si se necesitan en el futuro
        # import apps.centros_costos.signals
        pass
