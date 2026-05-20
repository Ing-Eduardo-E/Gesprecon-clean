"""
URLs API del módulo de Centros de Costos

Configura las rutas de la API para centros de costos y distribuciones.
"""
from django.urls import path, include
from rest_framework.routers import DefaultRouter

from ..viewsets.centro_costo_viewset import CentroCostoViewSet
from ..viewsets.distribucion_viewset import DistribucionViewSet


router = DefaultRouter()
router.register(r'centros', CentroCostoViewSet, basename='centro-costo')
router.register(r'distribuciones', DistribucionViewSet, basename='distribucion')


app_name = 'centros_costos'

urlpatterns = [
    path('', include(router.urls)),
]
