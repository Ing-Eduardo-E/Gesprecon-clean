from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import (
    CentroCostoCatalogoViewSet,
    DistribucionCentroCostoVigenciaViewSet,
    FestivoViewSet,
    ConfigEstampillaViewSet,
    ConfigRetencionTributariaViewSet,
)
from .api.responsables_views import ResponsableSistemaViewSet

router = DefaultRouter()
router.register(r'centros-costo-catalogo', CentroCostoCatalogoViewSet, basename='centro-costo-catalogo')
router.register(r'distribucion-vigencia', DistribucionCentroCostoVigenciaViewSet, basename='distribucion-centrocosto')
router.register(r'festivos', FestivoViewSet, basename='festivos')
router.register(r'estampillas', ConfigEstampillaViewSet, basename='estampillas')
router.register(r'retenciones', ConfigRetencionTributariaViewSet, basename='retenciones')
router.register(r'responsables-sistema', ResponsableSistemaViewSet, basename='responsables-sistema')

urlpatterns = [
    path('', include(router.urls)),
]
