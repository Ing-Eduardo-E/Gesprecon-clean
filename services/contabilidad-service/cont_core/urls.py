"""Router DRF — núcleo contable + libros + estados financieros."""

from __future__ import annotations

from django.urls import path
from rest_framework.routers import DefaultRouter

from .activos_views import (
    ActivoFijoViewSet,
    DepreciacionMensualViewSet,
)
from .chip_views import (
    CalendarioReportesViewSet,
    CambioRelevanteCGNViewSet,
    DeudorMorosoBDMEViewSet,
    EvaluacionECICViewSet,
    ReporteGeneradoViewSet,
)
from .sui_views import (
    MapeoTaxonomiaSUIViewSet,
    ReglaMapeoPUCViewSet,
    SIAF01View,
    SIAF03View,
    SIAF06AView,
    SUIFC01View,
    SUIFC03View,
    SUIFC04View,
    SUIFC09View,
    SUIFC15View,
    TaxonomiaSUIViewSet,
)
from .nomina_views import (
    ComprobanteEgresoNominaViewSet,
    ComprobantePagoPILAViewSet,
    FirmanteComprobanteEgresoViewSet,
)
from .eeff_views import (
    BalanceComprobacionView,
    ECPNView,
    EFEView,
    NotaEstadosFinancierosViewSet,
    ParametrizacionEntidadViewSet,
    PoliticaContableViewSet,
)
from .libros_views import (
    LibroAuxiliarBancosViewSet,
    LibroAuxiliarCajaViewSet,
    LibroDiarioViewSet,
    LibroMayorViewSet,
)
from .views import (
    ComprobanteContableViewSet,
    ConfiguracionContableViewSet,
    PeriodoContableViewSet,
    PlanCuentasViewSet,
    TipoComprobanteViewSet,
)
from .xbrl_views import (
    AperturaAPIView,
    CierreAnualAPIView,
    IFEGenerarAPIView,
    IFEGeneradoViewSet,
    ReglaXBRLViewSet,
    XBRLGenerarAPIView,
    XBRLGeneradoViewSet,
)

router = DefaultRouter()
router.register(r"plan-cuentas", PlanCuentasViewSet, basename="plan-cuentas")
router.register(r"tipos-comprobante", TipoComprobanteViewSet, basename="tipos-comprobante")
router.register(r"periodos", PeriodoContableViewSet, basename="periodos")
router.register(r"configuracion", ConfiguracionContableViewSet, basename="configuracion")
router.register(r"comprobantes", ComprobanteContableViewSet, basename="comprobantes")
router.register(r"libro-diario", LibroDiarioViewSet, basename="libro-diario")
router.register(r"libro-mayor", LibroMayorViewSet, basename="libro-mayor")
router.register(
    r"libro-auxiliar-bancos", LibroAuxiliarBancosViewSet, basename="libro-auxiliar-bancos"
)
router.register(
    r"libro-auxiliar-caja", LibroAuxiliarCajaViewSet, basename="libro-auxiliar-caja"
)
router.register(r"parametrizacion-eeff", ParametrizacionEntidadViewSet, basename="parametrizacion-eeff")
router.register(r"politicas", PoliticaContableViewSet, basename="politicas")
router.register(r"notas", NotaEstadosFinancierosViewSet, basename="notas")
router.register(r"activos-fijos", ActivoFijoViewSet, basename="activos-fijos")
router.register(
    r"depreciacion-mensual", DepreciacionMensualViewSet, basename="depreciacion-mensual"
)
router.register(r"egresos-nomina", ComprobanteEgresoNominaViewSet, basename="egresos-nomina")
router.register(r"firmantes-egreso", FirmanteComprobanteEgresoViewSet, basename="firmantes-egreso")
router.register(r"pagos-pila", ComprobantePagoPILAViewSet, basename="pagos-pila")
router.register(r"deudores-bdme", DeudorMorosoBDMEViewSet, basename="deudores-bdme")
router.register(r"evaluaciones-ecic", EvaluacionECICViewSet, basename="evaluaciones-ecic")
router.register(r"cambios-relevantes", CambioRelevanteCGNViewSet, basename="cambios-relevantes")
router.register(r"reportes-generados", ReporteGeneradoViewSet, basename="reportes-generados")
router.register(r"calendario-reportes", CalendarioReportesViewSet, basename="calendario-reportes")
router.register(r"taxonomia-sui", TaxonomiaSUIViewSet, basename="taxonomia-sui")
router.register(r"mapeo-sui", MapeoTaxonomiaSUIViewSet, basename="mapeo-sui")
router.register(r"reglas-mapeo", ReglaMapeoPUCViewSet, basename="reglas-mapeo")
router.register(r"xbrl/reglas", ReglaXBRLViewSet, basename="xbrl-reglas")
router.register(r"xbrl/generados", XBRLGeneradoViewSet, basename="xbrl-generados")
router.register(r"ife/generados", IFEGeneradoViewSet, basename="ife-generados")

urlpatterns = router.urls + [
    path("balance-comprobacion/", BalanceComprobacionView.as_view(), name="balance-comprobacion"),
    path("ecpn/", ECPNView.as_view(), name="ecpn"),
    path("efe/", EFEView.as_view(), name="efe"),
    path("sia/f01/", SIAF01View.as_view(), name="sia-f01"),
    path("sia/f03/", SIAF03View.as_view(), name="sia-f03"),
    path("sia/f06a/", SIAF06AView.as_view(), name="sia-f06a"),
    path("sui/fc01/", SUIFC01View.as_view(), name="sui-fc01"),
    path("sui/fc03/", SUIFC03View.as_view(), name="sui-fc03"),
    path("sui/fc04/", SUIFC04View.as_view(), name="sui-fc04"),
    path("sui/fc09/", SUIFC09View.as_view(), name="sui-fc09"),
    path("sui/fc15/", SUIFC15View.as_view(), name="sui-fc15"),
    path("xbrl/generar/", XBRLGenerarAPIView.as_view(), name="xbrl-generar"),
    path("ife/generar/", IFEGenerarAPIView.as_view(), name="ife-generar"),
    path("cierre-anual/", CierreAnualAPIView.as_view(), name="cierre-anual"),
    path("apertura/", AperturaAPIView.as_view(), name="apertura"),
]
