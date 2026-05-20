"""URLs de configuracion."""

from rest_framework.routers import DefaultRouter

from .views import (
    ConfiguracionDiasLaboralesHistorialViewSet,
    FestivoEmpresaViewSet,
    ResponsableRolDocumentoViewSet,
    ResponsableSistemaViewSet,
)

router = DefaultRouter()
router.register(r"festivos", FestivoEmpresaViewSet, basename="festivo-empresa")
router.register(
    r"configuracion/dias-laborales",
    ConfiguracionDiasLaboralesHistorialViewSet,
    basename="dias-laborales",
)
router.register(
    r"configuracion/responsables",
    ResponsableSistemaViewSet,
    basename="responsable-sistema",
)
router.register(
    r"configuracion/responsables-rol-documento",
    ResponsableRolDocumentoViewSet,
    basename="responsable-rol-documento",
)

urlpatterns = router.urls
