"""
URLs del módulo de Ingresos Presupuestales
"""
from django.urls import path, include
from rest_framework.routers import DefaultRouter
from apps.presupuestal.presentation.viewsets.ingresos import (
    IngresoProyectadoViewSet,
    IngresoReconocidoViewSet,
    IngresoRecaudadoViewSet,
    DRXCViewSet,
    ReintegroViewSet,
)

router = DefaultRouter()
router.register(r'proyectados', IngresoProyectadoViewSet, basename='ingreso-proyectado')
router.register(r'reconocidos', IngresoReconocidoViewSet, basename='ingreso-reconocido')
# URL 'recaudos' para coincidir con frontend (servicio usa /recaudos/)
router.register(r'recaudos', IngresoRecaudadoViewSet, basename='ingreso-recaudado')
# DRXC - Documentos de Recaudo por Clasificar
router.register(r'drxc', DRXCViewSet, basename='drxc')
# Reintegros de Ingresos (REI-YYYY-NNNN)
router.register(r'reintegros', ReintegroViewSet, basename='reintegro-ingreso')

urlpatterns = [
    path('', include(router.urls)),
]
