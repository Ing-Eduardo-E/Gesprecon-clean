"""
URLs API del módulo de Viáticos.

Endpoint base: /api/viaticos/
"""
from django.urls import path, include
from rest_framework.routers import DefaultRouter

from .views.comision_viewset import ComisionServicioViewSet
from .views.escala_viewset import EscalaViaticosViewSet
from .views.configuracion_viewset import ConfiguracionViaticosViewSet


router = DefaultRouter()
router.register(r'comisiones', ComisionServicioViewSet, basename='comision-servicio')
router.register(r'escala', EscalaViaticosViewSet, basename='escala-viaticos')
router.register(r'configuracion', ConfiguracionViaticosViewSet, basename='configuracion-viaticos')

app_name = 'viaticos'

urlpatterns = [
    path('', include(router.urls)),
]
