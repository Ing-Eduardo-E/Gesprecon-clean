"""
URLs para API de comun (vigencias, empresas, ubicación geográfica)
"""
from django.urls import path, include
from rest_framework.routers import DefaultRouter
from apps.comun.api.views.vigencia_views import VigenciaFiscalViewSet
from apps.comun.api.views.empresa_views import EmpresaViewSet
from apps.comun.api.views.catalogo_entidad_views import CatalogoEntidadViewSet
from apps.comun.api.views.ubicacion_views import DepartamentoViewSet, MunicipioViewSet

router = DefaultRouter()
router.register(r'vigencias', VigenciaFiscalViewSet, basename='vigencia')
router.register(r'empresa', EmpresaViewSet, basename='empresa')
router.register(r'catalogos-entidades', CatalogoEntidadViewSet, basename='catalogo-entidad')
router.register(r'departamentos', DepartamentoViewSet, basename='departamento')
router.register(r'municipios', MunicipioViewSet, basename='municipio')

urlpatterns = [
    path('', include(router.urls)),
]
