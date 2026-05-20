"""
URLs: Módulo de Nómina
Configuración de rutas para la API REST de nómina
"""
from apps.nomina.presentation.api.licencia_api import LicenciaEmpleadoViewSet

# ========================================
# APIs DE NÓMINA ELECTRÓNICA DIAN
# ========================================
from apps.nomina.presentation.api.nomina_electronica_api import NominaElectronicaViewSet
from apps.nomina.presentation.api.nomina_views import (
    ARLViewSet,
    BancoNominaViewSet,
    CajaCompensacionViewSet,
    ConfiguracionNominaViewSet,
    ConfiguracionRubroNominaViewSet,
    ControlVacacionesViewSet,
    DeduccionFijaViewSet,
    EmbargoViewSet,
    # Empleados
    EmpleadoViewSet,
    # Catálogos
    EPSViewSet,
    FondoCesantiasViewSet,
    FondoPensionViewSet,
    # Prestaciones y Retroactivos
    LiquidacionPrestacionesViewSet,
    # Dashboard
    NominaDashboardViewSet,
    NominaEmpleadoViewSet,
    # Novedades
    NovedadViewSet,
    # Configuración
    ParametrosAnualesViewSet,
    # Períodos y Nóminas
    PeriodoNominaViewSet,
    PrestamoViewSet,
    SimulacionRetroactivoViewSet,
    # Vacaciones
    SolicitudVacacionesViewSet,
)

# ========================================
# APIs DE FASE 5: API ENDPOINTS ACTUALIZADOS
# ========================================
from apps.nomina.presentation.api.preparacion_api import NominaPreparacionViewSet
from apps.nomina.presentation.api.validacion_views import ValidarAportesAsopagosView
from django.urls import include, path
from rest_framework.routers import DefaultRouter

# Router principal
router = DefaultRouter()

# Empleados
router.register(r'empleados', EmpleadoViewSet, basename='empleado')

# Períodos y Nóminas
router.register(r'periodos', PeriodoNominaViewSet, basename='periodo')
router.register(r'nominas-empleados', NominaEmpleadoViewSet, basename='nomina-empleado')

# Novedades
router.register(r'novedades', NovedadViewSet, basename='novedad')
router.register(r'deducciones-fijas', DeduccionFijaViewSet, basename='deduccion-fija')
router.register(r'prestamos', PrestamoViewSet, basename='prestamo')
router.register(r'embargos', EmbargoViewSet, basename='embargo')

# Vacaciones
router.register(r'vacaciones/solicitudes', SolicitudVacacionesViewSet, basename='solicitud-vacaciones')
router.register(r'vacaciones/control', ControlVacacionesViewSet, basename='control-vacaciones')

# Prestaciones y Retroactivos
router.register(r'liquidaciones-prestaciones', LiquidacionPrestacionesViewSet, basename='liquidacion-prestacion')
router.register(r'retroactivos/simulaciones', SimulacionRetroactivoViewSet, basename='simulacion-retroactivo')

# Configuración
router.register(r'parametros-anuales', ParametrosAnualesViewSet, basename='parametros-anuales')
router.register(r'configuracion', ConfiguracionNominaViewSet, basename='configuracion')
router.register(r'configuracion-rubros', ConfiguracionRubroNominaViewSet, basename='configuracion-rubro')

# Catálogos
router.register(r'catalogos/eps', EPSViewSet, basename='catalogo-eps')
router.register(r'catalogos/fondos-pension', FondoPensionViewSet, basename='catalogo-fondo-pension')
router.register(r'catalogos/fondos-cesantias', FondoCesantiasViewSet, basename='catalogo-fondo-cesantias')
router.register(r'catalogos/cajas-compensacion', CajaCompensacionViewSet, basename='catalogo-caja')
router.register(r'catalogos/arl', ARLViewSet, basename='catalogo-arl')
router.register(r'catalogos/bancos', BancoNominaViewSet, basename='catalogo-banco')

# Dashboard
router.register(r'dashboard', NominaDashboardViewSet, basename='dashboard')

# ========================================
# RUTAS DE FASE 5: API ENDPOINTS ACTUALIZADOS
# ========================================

# Preparación de Nómina
router.register(r'preparacion', NominaPreparacionViewSet, basename='nomina-preparacion')

# Licencias
router.register(r'licencias', LicenciaEmpleadoViewSet, basename='licencias')


# ========================================
# RUTAS DE NÓMINA ELECTRÓNICA DIAN
# ========================================
router.register(r'nomina-electronica', NominaElectronicaViewSet, basename='nomina-electronica')

# URL patterns
app_name = 'nomina'

urlpatterns = [
    path('', include(router.urls)),
    # Validación de cálculos vs ASOPAGOS
    path('validar-aportes/', ValidarAportesAsopagosView.as_view(), name='validar-aportes'),
]
