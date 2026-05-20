"""
Serializers del Módulo de Nómina
"""

from .serializers import (
    ARLSerializer,
    BancoNominaSerializer,
    CajaCompensacionSerializer,
    CalculoDeduccionesSerializer,
    CalculoDevengadosSerializer,
    # Cálculos
    CalculoNominaInputSerializer,
    CalculoNominaOutputSerializer,
    CargoNominaSerializer,
    CentroTrabajoSerializer,
    ConfiguracionNominaSerializer,
    DependenciaSerializer,
    DetalleNominaSerializer,
    EmpleadoCreateUpdateSerializer,
    EmpleadoDetailSerializer,
    # Empleados
    EmpleadoListSerializer,
    EmpleadoResumenSerializer,
    # Catálogos
    EPSSerializer,
    FondoCesantiasSerializer,
    FondoPensionesSerializer,
    HistorialCambioNominaSerializer,
    LiquidacionDefinitivaResponseSerializer,
    LiquidacionDefinitivaSerializer,
    LiquidacionPrestacionSerializer,
    NominaDetailSerializer,
    NominaEmpleadoSerializer,
    NominaListSerializer,
    NovedadCreateSerializer,
    # Novedades
    NovedadListSerializer,
    NovedadMasivaSerializer,
    # Sistema
    ParametroSistemaNominaSerializer,
    PeriodoNominaCreateSerializer,
    # Períodos y Nómina
    PeriodoNominaSerializer,
    # Prestaciones
    ProvisionPrestacionSerializer,
    ResumenNominaSerializer,
    RetroactivoCreateSerializer,
    # Retroactivos
    RetroactivoSerializer,
    TipoContratoSerializer,
    TipoDocumentoSerializer,
)

__all__ = [
    # Catálogos
    'EPSSerializer',
    'FondoPensionesSerializer',
    'FondoCesantiasSerializer',
    'CajaCompensacionSerializer',
    'ARLSerializer',
    'BancoNominaSerializer',
    'CargoNominaSerializer',
    'TipoContratoSerializer',
    'TipoDocumentoSerializer',
    'CentroTrabajoSerializer',
    'DependenciaSerializer',
    
    # Empleados
    'EmpleadoListSerializer',
    'EmpleadoDetailSerializer',
    'EmpleadoCreateUpdateSerializer',
    'EmpleadoResumenSerializer',
    
    # Períodos y Nómina
    'PeriodoNominaSerializer',
    'PeriodoNominaCreateSerializer',
    'NominaListSerializer',
    'NominaDetailSerializer',
    'NominaEmpleadoSerializer',
    'DetalleNominaSerializer',
    
    # Novedades
    'NovedadListSerializer',
    'NovedadCreateSerializer',
    'NovedadMasivaSerializer',
    
    # Prestaciones
    'ProvisionPrestacionSerializer',
    'LiquidacionPrestacionSerializer',
    'LiquidacionDefinitivaSerializer',
    'LiquidacionDefinitivaResponseSerializer',
    
    # Retroactivos
    'RetroactivoSerializer',
    'RetroactivoCreateSerializer',
    
    # Sistema
    'ParametroSistemaNominaSerializer',
    'ConfiguracionNominaSerializer',
    'HistorialCambioNominaSerializer',
    
    # Cálculos
    'CalculoNominaInputSerializer',
    'CalculoDevengadosSerializer',
    'CalculoDeduccionesSerializer',
    'CalculoNominaOutputSerializer',
    'ResumenNominaSerializer',
]
