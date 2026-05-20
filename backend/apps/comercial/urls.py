from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views.viewsets import (
    ConceptoFacturacionViewSet, TarifaViewSet, SuscriptorViewSet,
    MicromedicionViewSet, FacturaViewSet, RecaudoComercialViewSet,
    ParametrosFacturacionViewSet
)
from .views.periodo_viewset import PeriodoFacturacionViewSet
from .views.reportes_viewset import ReportesViewSet
from .recaudos.views import AcuerdoPagoViewSet

router = DefaultRouter()
router.register(r'conceptos', ConceptoFacturacionViewSet)
router.register(r'tarifas', TarifaViewSet, basename='comercial-tarifas')
router.register(r'suscriptores', SuscriptorViewSet, basename='comercial-suscriptores')
router.register(r'micromediciones', MicromedicionViewSet, basename='comercial-micromediciones')
router.register(r'facturas', FacturaViewSet, basename='comercial-facturas')
router.register(r'recaudos', RecaudoComercialViewSet, basename='comercial-recaudos')
router.register(r'parametros', ParametrosFacturacionViewSet, basename='comercial-parametros')

# Nuevos endpoints - Preliquidación/Liquidación
router.register(r'periodos', PeriodoFacturacionViewSet, basename='comercial-periodos')
router.register(r'reportes', ReportesViewSet, basename='comercial-reportes')

# FASE 2: Acuerdos de Pago
router.register(r'acuerdos-pago', AcuerdoPagoViewSet, basename='comercial-acuerdos-pago')

urlpatterns = [
    path('', include(router.urls)),
]
