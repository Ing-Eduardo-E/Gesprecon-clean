"""
URLs para el módulo de contratación
"""
from django.urls import path, include
from rest_framework.routers import DefaultRouter

from .views import (
    ProcesoContratacionViewSet,
    ContratoViewSet,
    GarantiaViewSet,
    ModificacionContratoViewSet,
    EstudioPrevioViewSet,
    DocumentoContractualViewSet,
    PlantillaProcesoViewSet,
    SecopConsultaView,
    IASugerenciaObjetoObligacionesView,
)

# Crear router
router = DefaultRouter()

# Registrar ViewSets
router.register(r'procesos', ProcesoContratacionViewSet, basename='proceso-contratacion')
router.register(r'contratos', ContratoViewSet, basename='contrato')
router.register(r'garantias', GarantiaViewSet, basename='garantia')
router.register(r'modificaciones', ModificacionContratoViewSet, basename='modificacion-contrato')
router.register(r'estudios-previos', EstudioPrevioViewSet, basename='estudio-previo')
router.register(r'documentos', DocumentoContractualViewSet, basename='documento-contractual')
router.register(r'plantillas', PlantillaProcesoViewSet, basename='plantilla-proceso')

urlpatterns = [
    path('', include(router.urls)),
    # Consulta externa SECOP II (proxy a datos.gov.co)
    path('secop/consulta/', SecopConsultaView.as_view(), name='secop-consulta'),
    # IA: sugerencia de objeto y obligaciones del contrato
    path('ia/sugerir-objeto-obligaciones/', IASugerenciaObjetoObligacionesView.as_view(), name='ia-sugerir-objeto-obligaciones'),
]
