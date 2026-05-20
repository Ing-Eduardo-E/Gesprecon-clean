"""
URLs para API de Modificaciones Presupuestales

NOTA 2025-11-25: Endpoints de certificaciones eliminados
- El modelo CertificacionModificacion fue eliminado
- El flujo de aprobaciones se simplificó (todo va por ActoAdministrativo)
"""
from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import ModificacionesPresupuestalesViewSet

router = DefaultRouter()
router.register(r'', ModificacionesPresupuestalesViewSet, basename='modificaciones')

urlpatterns = [
    # Rutas del router
    *router.urls,
]
