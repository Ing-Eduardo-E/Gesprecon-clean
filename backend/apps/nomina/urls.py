"""
URLs del Módulo de Nómina
Adaptado a nuevos modelos (FASE 1 completada)
"""
from apps.nomina.presentation.api.licencia_api import LicenciaEmpleadoViewSet
from apps.nomina.presentation.api.nomina_electronica_api import NominaElectronicaViewSet
from apps.nomina.presentation.api.nomina_views import (
    ARLViewSet,
    BancoNominaViewSet,
    CajaCompensacionViewSet,
    ConfiguracionNominaViewSet,
    ConfiguracionRubroNominaViewSet,
    ControlVacacionesViewSet,
    # Novedades avanzadas
    DeduccionFijaViewSet,
    EmbargoViewSet,
    EmpleadoViewSet,
    # Catálogos
    EPSViewSet,
    FondoCesantiasViewSet,
    FondoPensionViewSet,
    # Prestaciones y Retroactivos
    LiquidacionPrestacionesViewSet,
    NominaDashboardViewSet,
    NominaEmpleadoViewSet,
    NovedadViewSet,
    ParametrosAnualesViewSet,
    PeriodoNominaViewSet,
    PrestamoViewSet,
    SimulacionRetroactivoViewSet,
    # Vacaciones
    SolicitudVacacionesViewSet,
)
from apps.nomina.presentation.api.preparacion_api import NominaPreparacionViewSet
from apps.nomina.presentation.api.validacion_views import ValidarAportesAsopagosView
from django.urls import include, path
from rest_framework.routers import DefaultRouter

router = DefaultRouter()

# Entidades principales
router.register(r'empleados', EmpleadoViewSet, basename='nomina-empleado')
router.register(r'novedades', NovedadViewSet, basename='nomina-novedad')
router.register(r'periodos', PeriodoNominaViewSet, basename='nomina-periodo')
router.register(r'nominas-empleados', NominaEmpleadoViewSet, basename='nomina-nomina-empleado')
router.register(r'parametros-anuales', ParametrosAnualesViewSet, basename='nomina-parametros')
router.register(r'configuracion', ConfiguracionNominaViewSet, basename='nomina-configuracion')
router.register(r'dashboard', NominaDashboardViewSet, basename='nomina-dashboard')
router.register(r'configuracion-rubros', ConfiguracionRubroNominaViewSet, basename='nomina-config-rubros')

# Novedades avanzadas
router.register(r'deducciones-fijas', DeduccionFijaViewSet, basename='nomina-deduccion-fija')
router.register(r'prestamos', PrestamoViewSet, basename='nomina-prestamo')
router.register(r'embargos', EmbargoViewSet, basename='nomina-embargo')

# Vacaciones
router.register(r'vacaciones/solicitudes', SolicitudVacacionesViewSet, basename='nomina-solicitud-vacaciones')
router.register(r'vacaciones/control', ControlVacacionesViewSet, basename='nomina-control-vacaciones')

# Prestaciones y Retroactivos
router.register(r'liquidaciones-prestaciones', LiquidacionPrestacionesViewSet, basename='liquidacion-prestacion')
router.register(r'retroactivos/simulaciones', SimulacionRetroactivoViewSet, basename='simulacion-retroactivo')

# Nota: El endpoint /prorrateo-cc ha sido removido en favor del módulo centros_costos
# Usar: /centros-costos/distribuciones/ para configurar distribuciones porcentuales

# Catálogos
router.register(r'catalogos/eps', EPSViewSet, basename='nomina-eps')
router.register(r'catalogos/fondos-pension', FondoPensionViewSet, basename='nomina-fondo-pension')
router.register(r'catalogos/fondos-cesantias', FondoCesantiasViewSet, basename='nomina-fondo-cesantias')
router.register(r'catalogos/cajas-compensacion', CajaCompensacionViewSet, basename='nomina-caja-compensacion')
router.register(r'catalogos/bancos', BancoNominaViewSet, basename='nomina-banco')
router.register(r'catalogos/arl', ARLViewSet, basename='nomina-arl')

# Preparación de Nómina y Licencias
router.register(r'preparacion', NominaPreparacionViewSet, basename='nomina-preparacion')
router.register(r'licencias', LicenciaEmpleadoViewSet, basename='nomina-licencia')

# Nómina Electrónica DIAN
router.register(r'nomina-electronica', NominaElectronicaViewSet, basename='nomina-electronica')

urlpatterns = [
    path('', include(router.urls)),
    path('validar-aportes/', ValidarAportesAsopagosView.as_view(), name='validar-aportes'),
]
