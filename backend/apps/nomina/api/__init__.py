"""
API del Módulo de Nómina

ViewSets disponibles:
- Catálogos: EPS, FondoPensiones, FondoCesantias, CajaCompensacion, ARL, etc.
- Empleados: CRUD completo de empleados
- Períodos y Nóminas: Gestión de períodos y procesamiento de nómina
- Novedades: Registro y aprobación de novedades
- Prestaciones: Provisiones y liquidaciones
- Configuración: Parámetros del sistema
"""

from .views import (
    ARLViewSet,
    BancoNominaViewSet,
    CajaCompensacionViewSet,
    CargoNominaViewSet,
    CentroTrabajoViewSet,
    ConfiguracionNominaViewSet,
    DependenciaViewSet,
    # Empleados
    EmpleadoViewSet,
    # Catálogos
    EPSViewSet,
    FondoCesantiasViewSet,
    FondoPensionesViewSet,
    HistorialCambioNominaViewSet,
    LiquidacionPrestacionViewSet,
    NominaViewSet,
    # Novedades
    NovedadViewSet,
    # Configuración
    ParametroSistemaNominaViewSet,
    # Períodos y Nómina
    PeriodoNominaViewSet,
    # Prestaciones
    ProvisionPrestacionViewSet,
    # Retroactivos
    RetroactivoViewSet,
    TipoContratoViewSet,
    TipoDocumentoViewSet,
)

__all__ = [
    'EPSViewSet',
    'FondoPensionesViewSet',
    'FondoCesantiasViewSet',
    'CajaCompensacionViewSet',
    'ARLViewSet',
    'BancoNominaViewSet',
    'CargoNominaViewSet',
    'TipoContratoViewSet',
    'TipoDocumentoViewSet',
    'CentroTrabajoViewSet',
    'DependenciaViewSet',
    'EmpleadoViewSet',
    'PeriodoNominaViewSet',
    'NominaViewSet',
    'NovedadViewSet',
    'ProvisionPrestacionViewSet',
    'LiquidacionPrestacionViewSet',
    'RetroactivoViewSet',
    'ParametroSistemaNominaViewSet',
    'ConfiguracionNominaViewSet',
    'HistorialCambioNominaViewSet',
]
