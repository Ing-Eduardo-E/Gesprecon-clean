"""
SERIALIZERS: Módulo de Nómina
Exporta todos los serializers del módulo de presentación
"""

# Empleados
# CDPs Anuales y Propuestas
from .cdp_anual_serializers import (
    AjusteCDPSerializer,
    AprobarPropuestaSerializer,
    CDPNominaAnualDetailSerializer,
    CDPNominaAnualDetalleSerializer,
    CDPNominaAnualListSerializer,
    PropuestaCDPAnualDetailSerializer,
    PropuestaCDPAnualListSerializer,
    PropuestaCDPCreateSerializer,
    RechazarPropuestaSerializer,
)

# Configuración y Catálogos
from .configuracion_serializers import (
    ARLSerializer,
    AuditoriaCalculoSerializer,
    BancoNominaSerializer,
    CajaCompensacionSerializer,
    ConfiguracionContableSerializer,
    ConfiguracionNominaSerializer,
    ConfiguracionNominaUpdateSerializer,
    ConfiguracionRubroNominaSerializer,
    DashboardNominaSerializer,
    EPSSerializer,
    FondoCesantiasSerializer,
    FondoPensionSerializer,
    ParametrosAnualesCreateSerializer,
    ParametrosAnualesSerializer,
    RangoRetencionSerializer,
    ResumenPeriodoSerializer,
    TablaRetencionCreateSerializer,
    TablaRetencionSerializer,
    TipoNovedadSerializer,
)
from .empleado_serializers import (
    BeneficiarioDisponibleSerializer,
    BeneficiarioNestedSerializer,
    CambioCargoSerializer,
    CambioSalarioSerializer,
    EmpleadoCreateSerializer,
    EmpleadoDetailSerializer,
    EmpleadoDocumentoSerializer,
    EmpleadoListSerializer,
    EmpleadoUpdateSerializer,
    EmpleadoVincularSerializer,
    HistoricoCargoSerializer,
    HistoricoSalarioSerializer,
    RetiroEmpleadoSerializer,
)

# Licencias
from .licencia_serializers import (
    ActivarLicenciaSerializer,
    AprobarLicenciaSerializer,
    FinalizarLicenciaSerializer,
    LicenciaEmpleadoCreateSerializer,
    LicenciaEmpleadoDetailSerializer,
    LicenciaEmpleadoListSerializer,
    LicenciasActivasPeriodoSerializer,
    LicenciaTipoSerializer,
    RechazarLicenciaSerializer,
)

# Nómina Electrónica
from .nomina_electronica_serializers import (
    ConfigNESerializer,
    DocumentoNEDetailSerializer,
    DocumentoNEListSerializer,
    EnviarDocumentoSerializer,
    EstadisticasNESerializer,
    GenerarDocumentoSerializer,
    GenerarPeriodoSerializer,
    NotaAjusteSerializer,
    ResultadoEnvioSerializer,
    ResultadoGeneracionSerializer,
    ResumenGeneracionSerializer,
)

# Nómina y Períodos
from .nomina_serializers import (
    AprobarNominaSerializer,
    CalcularNominaSerializer,
    CerrarPeriodoSerializer,
    NominaEmpleadoDetailSerializer,
    NominaEmpleadoListSerializer,
    PagarNominaSerializer,
    PagarPlanillaPILASerializer,
    PeriodoNominaCreateSerializer,
    PeriodoNominaDetailSerializer,
    PeriodoNominaListSerializer,
    ReabrirPeriodoSerializer,
    ReporteNominaSerializer,
)

# Novedades
from .novedad_serializers import (
    AprobarNovedadSerializer,
    AprobarPrestamoSerializer,
    DeduccionFijaCreateSerializer,
    DeduccionFijaSerializer,
    EmbargoCreateSerializer,
    EmbargoSerializer,
    NovedadCreateSerializer,
    NovedadDetailSerializer,
    NovedadListSerializer,
    PrestamoCreateSerializer,
    PrestamoSerializer,
    RechazarNovedadSerializer,
)

# ========================================
# SERIALIZERS DE FASE 5: API ENDPOINTS ACTUALIZADOS
# ========================================
# Preparación de Nómina
from .preparacion_serializers import (
    CompletarPasoSerializer,
    CrearEstadoPreparacionSerializer,
    EstadoPreparacionDetalladoSerializer,
    EstadoPreparacionSerializer,
)

# Prestaciones
from .prestacion_serializers import (
    AprobarVacacionesSerializer,
    CompensarVacacionesSerializer,
    ControlVacacionesSerializer,
    DetalleLiquidacionPrestacionSerializer,
    LiquidacionPrestacionesCreateSerializer,
    LiquidacionPrestacionesDetailSerializer,
    LiquidacionPrestacionesListSerializer,
    PrestacionSocialCalculoSerializer,
    PrestacionSocialSerializer,
    RechazarVacacionesSerializer,
    RetroactivoPrestacionesSerializer,
    SolicitudVacacionesCreateSerializer,
    SolicitudVacacionesDetailSerializer,
    SolicitudVacacionesListSerializer,
)

# Retroactivos
from .retroactivo_serializers import (
    AprobarSimulacionSerializer,
    DetalleSimulacionRetroactivoSerializer,
    LiquidacionRetroactivoSerializer,
    LiquidarRetroactivoSerializer,
    SimulacionRetroactivoCreateSerializer,
    SimulacionRetroactivoDetailSerializer,
    SimulacionRetroactivoListSerializer,
    SimulacionRetroactivoMasivaSerializer,
)

__all__ = [
    # Empleados
    'HistoricoSalarioSerializer',
    'HistoricoCargoSerializer',
    'EmpleadoDocumentoSerializer',
    'BeneficiarioNestedSerializer',
    'EmpleadoListSerializer',
    'EmpleadoDetailSerializer',
    'EmpleadoCreateSerializer',
    'EmpleadoUpdateSerializer',
    'CambioSalarioSerializer',
    'CambioCargoSerializer',
    'RetiroEmpleadoSerializer',
    # Nómina
    'NominaEmpleadoListSerializer',
    'NominaEmpleadoDetailSerializer',
    'PeriodoNominaListSerializer',
    'PeriodoNominaDetailSerializer',
    'PeriodoNominaCreateSerializer',
    'CalcularNominaSerializer',
    'AprobarNominaSerializer',
    'PagarNominaSerializer',
    'ReporteNominaSerializer',
    'CerrarPeriodoSerializer',
    'ReabrirPeriodoSerializer',
    'PagarPlanillaPILASerializer',
    # Novedades
    'NovedadListSerializer',
    'NovedadDetailSerializer',
    'NovedadCreateSerializer',
    'AprobarNovedadSerializer',
    'RechazarNovedadSerializer',
    'DeduccionFijaSerializer',
    'DeduccionFijaCreateSerializer',
    'PrestamoSerializer',
    'PrestamoCreateSerializer',
    'AprobarPrestamoSerializer',
    'EmbargoSerializer',
    'EmbargoCreateSerializer',
    # Prestaciones
    'PrestacionSocialSerializer',
    'PrestacionSocialCalculoSerializer',
    'DetalleLiquidacionPrestacionSerializer',
    'LiquidacionPrestacionesListSerializer',
    'LiquidacionPrestacionesDetailSerializer',
    'LiquidacionPrestacionesCreateSerializer',
    'RetroactivoPrestacionesSerializer',
    'ControlVacacionesSerializer',
    'SolicitudVacacionesListSerializer',
    'SolicitudVacacionesDetailSerializer',
    'SolicitudVacacionesCreateSerializer',
    'AprobarVacacionesSerializer',
    'RechazarVacacionesSerializer',
    'CompensarVacacionesSerializer',
    # Retroactivos
    'DetalleSimulacionRetroactivoSerializer',
    'SimulacionRetroactivoListSerializer',
    'SimulacionRetroactivoDetailSerializer',
    'SimulacionRetroactivoCreateSerializer',
    'SimulacionRetroactivoMasivaSerializer',
    'LiquidacionRetroactivoSerializer',
    'AprobarSimulacionSerializer',
    'LiquidarRetroactivoSerializer',
    # Configuración
    'EPSSerializer',
    'FondoPensionSerializer',
    'FondoCesantiasSerializer',
    'CajaCompensacionSerializer',
    'ARLSerializer',
    'BancoNominaSerializer',
    'TipoNovedadSerializer',
    'ConfiguracionNominaSerializer',
    'ConfiguracionNominaUpdateSerializer',
    'ParametrosAnualesSerializer',
    'ParametrosAnualesCreateSerializer',
    'RangoRetencionSerializer',
    'TablaRetencionSerializer',
    'TablaRetencionCreateSerializer',
    'ConfiguracionContableSerializer',
    'AuditoriaCalculoSerializer',
    'DashboardNominaSerializer',
    'ResumenPeriodoSerializer',
    'ConfiguracionRubroNominaSerializer',
    # ========================================
    # SERIALIZERS DE FASE 5: API ENDPOINTS ACTUALIZADOS
    # ========================================
    # Preparación de Nómina
    'EstadoPreparacionSerializer',
    'EstadoPreparacionDetalladoSerializer',
    'CompletarPasoSerializer',
    'CrearEstadoPreparacionSerializer',
    # CDPs Anuales y Propuestas
    'CDPNominaAnualListSerializer',
    'CDPNominaAnualDetailSerializer',
    'CDPNominaAnualDetalleSerializer',
    'PropuestaCDPAnualListSerializer',
    'PropuestaCDPAnualDetailSerializer',
    'PropuestaCDPCreateSerializer',
    'AprobarPropuestaSerializer',
    'RechazarPropuestaSerializer',
    'AjusteCDPSerializer',
    # Licencias
    'LicenciaEmpleadoListSerializer',
    'LicenciaEmpleadoDetailSerializer',
    'LicenciaEmpleadoCreateSerializer',
    'LicenciaTipoSerializer',
    'LicenciasActivasPeriodoSerializer',
    'AprobarLicenciaSerializer',
    'RechazarLicenciaSerializer',
    'ActivarLicenciaSerializer',
    'FinalizarLicenciaSerializer',
    # Nómina Electrónica
    'DocumentoNEListSerializer',
    'DocumentoNEDetailSerializer',
    'ConfigNESerializer',
    'GenerarDocumentoSerializer',
    'GenerarPeriodoSerializer',
    'EnviarDocumentoSerializer',
    'NotaAjusteSerializer',
    'EstadisticasNESerializer',
    'ResultadoGeneracionSerializer',
    'ResultadoEnvioSerializer',
    'ResumenGeneracionSerializer',
]
