"""
Configuración de la aplicación de Viáticos

Módulo para gestión de comisiones de servicio y viáticos
en entidades públicas colombianas.
Normativa: Decreto 568/1996 Art. 34, Ley 136/1994, Decreto 1083/2015.
"""
from django.apps import AppConfig


class ViaticosConfig(AppConfig):
    """Configuración del módulo de Viáticos"""
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'apps.viaticos'
    verbose_name = 'Viáticos'
