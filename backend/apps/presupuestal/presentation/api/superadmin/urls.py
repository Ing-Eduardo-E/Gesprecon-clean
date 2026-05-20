"""
URLs para API SuperAdmin de Catálogos Maestros y Contables
"""
from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import CatalogoMaestroViewSet, CatalogoContableViewSet

router = DefaultRouter()
router.register(r'catalogos-maestros', CatalogoMaestroViewSet, basename='catalogo-maestro')
router.register(r'catalogos-contables', CatalogoContableViewSet, basename='catalogo-contable')

urlpatterns = [
    path('', include(router.urls)),
]
