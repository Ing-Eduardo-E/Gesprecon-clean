"""
URLs del módulo EICE (Empresas Industriales y Comerciales del Estado)
Estructura presupuestal específica para EICE
"""
from django.urls import path, include
from rest_framework.routers import DefaultRouter

from apps.presupuestal.presentation.viewsets.eice import (
    DisponibilidadCajaViewSet,
    ExcedenteFinancieroViewSet,
    GastoOperacionComercialViewSet,
)

router = DefaultRouter()
router.register(r'disponibilidad-caja', DisponibilidadCajaViewSet, basename='disponibilidad-caja')
router.register(r'excedentes', ExcedenteFinancieroViewSet, basename='excedentes-financieros')
router.register(r'gastos-comerciales', GastoOperacionComercialViewSet, basename='gastos-comerciales')

urlpatterns = [
    path('', include(router.urls)),
]
