"""
URLs para API de Catálogos
"""
from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import (
    CatalogoPresupuestalViewSet,
    CatalogoContableViewSet,
    CatalogoContraloriaViewSet,
)

router = DefaultRouter()
router.register(r'catalogos-presupuestales', CatalogoPresupuestalViewSet, basename='catalogo-presupuestal')
router.register(r'catalogos-contables', CatalogoContableViewSet, basename='catalogo-contable')
router.register(r'catalogos-contraloria', CatalogoContraloriaViewSet, basename='catalogo-contraloria')

urlpatterns = [
    path('', include(router.urls)),
]
