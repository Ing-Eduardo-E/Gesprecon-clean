from django.urls import path, include
from rest_framework.routers import DefaultRouter
from apps.contabilidad.presentation.api.views.contabilidad_views import (
    TipoComprobanteViewSet,
    ComprobanteContableViewSet,
    PlanCuentasViewSet,
    DashboardViewSet,
    TaxonomiaSUIViewSet,
    MapeoTaxonomiaSUIViewSet,
    ReglaMapeoPUCViewSet,
    MapeoPersonalizadoEmpresaViewSet,
    LibroDiarioViewSet,
    LibroMayorViewSet,
    LibroAuxiliarBancosViewSet,
    ConfiguracionContableViewSet,
    InformesTrimestralesViewSet,
    CierreAnualViewSet,
    # RCP-CGN nuevos
    PeriodoContableViewSet,
    SoporteContableViewSet,
    ParametrizacionEntidadViewSet,
    PoliticaContableViewSet,
    NotaEstadosFinancierosViewSet,
    BalanceComprobacionViewSet,
    ContabilidadInicialViewSet,
    ComprobanteEgresoNominaViewSet,
    ComprobantePagoPILAViewSet,
    ECPNViewSet,
    EFEViewSet,
)
from apps.contabilidad.presentation.api.views.reportes_views import (
    ExportacionReportesViewSet,
    CentroServicioViewSet,
    EntidadPublicaCGNViewSet,
    OperacionReciprocaViewSet,
    DeudorMorosoBDMEViewSet,
    EvaluacionECICViewSet,
    ReporteGeneradoViewSet,
    CalendarioReportesViewSet,
)

router = DefaultRouter()

# ── Contabilidad general ──
# Nota: Los centros de costos ahora están disponibles en el módulo centros_costos
# router.register(r'centros-costo', CentroCostoViewSet)
router.register(r'tipos-comprobante', TipoComprobanteViewSet)
router.register(r'comprobantes', ComprobanteContableViewSet)
router.register(r'plan-cuentas', PlanCuentasViewSet)
router.register(r'dashboard', DashboardViewSet, basename='dashboard')
router.register(r'taxonomia-sui', TaxonomiaSUIViewSet)
router.register(r'mapeo-sui', MapeoTaxonomiaSUIViewSet)
router.register(r'reglas-mapeo', ReglaMapeoPUCViewSet, basename='reglas-mapeo')
router.register(r'mapeo-personalizado', MapeoPersonalizadoEmpresaViewSet, basename='mapeo-personalizado')
router.register(r'libro-diario', LibroDiarioViewSet)
router.register(r'libro-mayor', LibroMayorViewSet)
router.register(r'libro-auxiliar-bancos', LibroAuxiliarBancosViewSet)
router.register(r'configuracion', ConfiguracionContableViewSet, basename='configuracion')
router.register(r'informes-trimestrales', InformesTrimestralesViewSet, basename='informes-trimestrales')
router.register(r'cierre-anual', CierreAnualViewSet, basename='cierre-anual')

# ── RCP-CGN nuevos ──
router.register(r'periodos', PeriodoContableViewSet, basename='periodos')
router.register(r'soportes', SoporteContableViewSet, basename='soportes')
router.register(r'parametrizacion', ParametrizacionEntidadViewSet, basename='parametrizacion')
router.register(r'politicas', PoliticaContableViewSet, basename='politicas')
router.register(r'notas', NotaEstadosFinancierosViewSet, basename='notas')
router.register(r'balance-comprobacion', BalanceComprobacionViewSet, basename='balance-comprobacion')
router.register(r'contabilidad-inicial', ContabilidadInicialViewSet, basename='contabilidad-inicial')
router.register(r'egresos-nomina', ComprobanteEgresoNominaViewSet, basename='egresos-nomina')
router.register(r'pagos-pila', ComprobantePagoPILAViewSet, basename='pagos-pila')
router.register(r'ecpn', ECPNViewSet, basename='ecpn')
router.register(r'efe', EFEViewSet, basename='efe')

# ── Exportación de Reportes ──
router.register(r'exportacion', ExportacionReportesViewSet, basename='exportacion')

# ── Datos maestros de reportes ──
router.register(r'centros-servicio', CentroServicioViewSet)
router.register(r'entidades-cgn', EntidadPublicaCGNViewSet)
router.register(r'operaciones-reciprocas', OperacionReciprocaViewSet)
router.register(r'deudores-bdme', DeudorMorosoBDMEViewSet)
router.register(r'evaluaciones-ecic', EvaluacionECICViewSet)
router.register(r'reportes-generados', ReporteGeneradoViewSet)
router.register(r'calendario-reportes', CalendarioReportesViewSet)

urlpatterns = [
    path('', include(router.urls)),
]

