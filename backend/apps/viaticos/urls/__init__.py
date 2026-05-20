"""
URLs del módulo de Viáticos.
Re-exporta las URLs de la API.
"""
from ..presentation.api.urls import urlpatterns, app_name

__all__ = ['urlpatterns', 'app_name']
