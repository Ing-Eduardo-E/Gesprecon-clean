"""
URLs del módulo de Reservas Presupuestales y Cuentas por Pagar.

Basado en Art. 89 del Decreto 111 de 1996:
- Reservas Presupuestales: Compromisos no cumplidos al 31 de diciembre
- Cuentas por Pagar: Obligaciones causadas con bienes/servicios recibidos
"""
from django.urls import path, include
from rest_framework.routers import DefaultRouter

from apps.presupuestal.presentation.viewsets.reservas import ReservaPresupuestalViewSet

app_name = 'reservas'

router = DefaultRouter()
router.register(r'', ReservaPresupuestalViewSet, basename='reservas')

urlpatterns = [
    path('', include(router.urls)),
]
