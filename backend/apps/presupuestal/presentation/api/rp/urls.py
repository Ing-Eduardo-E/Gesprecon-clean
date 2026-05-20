"""
URLs para RP (Registros Presupuestales)
"""
from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import RPViewSet
from . import reportes

router = DefaultRouter()
router.register(r'', RPViewSet, basename='registros-presupuestales')

urlpatterns = [
    path('', include(router.urls)),
    # Reportes específicos
    path('reportes/por-estado/', reportes.reporte_rps_por_estado, name='reporte-por-estado'),
    path('reportes/por-tipo-contrato/', reportes.reporte_rps_por_tipo_contrato, name='reporte-por-tipo'),
    path('reportes/diferencias-pendientes/', reportes.reporte_diferencias_pendientes, name='reporte-diferencias'),
    path('reportes/cronograma-pagos/', reportes.reporte_cronograma_pagos, name='reporte-cronograma'),
    path('reportes/ejecucion/', reportes.reporte_ejecucion_rps, name='reporte-ejecucion'),
    path('reportes/beneficiarios-top/', reportes.reporte_beneficiarios_top, name='reporte-beneficiarios'),
    path('reportes/cumplimiento-fechas/', reportes.reporte_cumplimiento_fechas, name='reporte-fechas'),
]
