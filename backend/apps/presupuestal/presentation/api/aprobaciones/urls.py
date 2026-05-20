"""
URLs para el módulo de aprobaciones presupuestales
"""
from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import AprobacionPresupuestalViewSet

# Configurar el router
router = DefaultRouter()
router.register(r'', AprobacionPresupuestalViewSet, basename='aprobaciones-presupuestales')

# URLs
urlpatterns = [
    path('', include(router.urls)),
]
