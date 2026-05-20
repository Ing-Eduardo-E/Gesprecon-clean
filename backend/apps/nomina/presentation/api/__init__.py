"""
API: Módulo de Nómina
ViewSets para la API REST
"""
from .nomina_views import (
    ARLViewSet,
    BancoNominaViewSet,
    CajaCompensacionViewSet,
    ConfiguracionNominaViewSet,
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

__all__ = [
    # Empleados
    'EmpleadoViewSet',
    # Períodos y Nóminas
    'PeriodoNominaViewSet',
    'NominaEmpleadoViewSet',
    # Novedades
    'NovedadViewSet',
    'DeduccionFijaViewSet',
    'PrestamoViewSet',
    'EmbargoViewSet',
    # Vacaciones
    'SolicitudVacacionesViewSet',
    'ControlVacacionesViewSet',
    # Prestaciones y Retroactivos
    'LiquidacionPrestacionesViewSet',
    'SimulacionRetroactivoViewSet',
    # Configuración
    'ParametrosAnualesViewSet',
    'ConfiguracionNominaViewSet',
    # Catálogos
    'EPSViewSet',
    'FondoPensionViewSet',
    'FondoCesantiasViewSet',
    'CajaCompensacionViewSet',
    'ARLViewSet',
    'BancoNominaViewSet',
    # Dashboard
    'NominaDashboardViewSet',
]
