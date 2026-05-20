"""
URLs para API de Rubros Presupuestales
"""
from rest_framework.routers import DefaultRouter
from django.urls import path, include

from .views import RubroPresupuestalViewSet

# Crear router para el ViewSet
router = DefaultRouter()
router.register(r'', RubroPresupuestalViewSet, basename='rubro')

urlpatterns = [
    path('', include(router.urls)),
]
