"""
Configuración de la aplicación Presupuestal
Módulo para gestión de presupuesto público colombiano
"""
from django.apps import AppConfig


class PresupuestalConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'apps.presupuestal'
    verbose_name = 'Ejecución Presupuestal'

    def ready(self):
        """
        Código a ejecutar cuando la aplicación esté lista
        """
        # Importar signals si se necesitan
        # import apps.presupuestal.signals
        pass
