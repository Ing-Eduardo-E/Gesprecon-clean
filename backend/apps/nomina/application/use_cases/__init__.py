"""
Application Layer - Use Cases
Módulo de Nómina para Sector Público Colombiano

Este módulo contiene todos los casos de uso que orquestan
la lógica de negocio de nómina.
"""

# Cálculo de Nómina
from .calcular_nomina_use_case import (
    CalcularNominaUseCase,
    ResultadoCalculoNomina,
)

# Catálogos y Conceptos
from .catalogos_conceptos_use_cases import (
    ObtenerARLUseCase,
    ObtenerBancosUseCase,
    ObtenerCajasCompensacionUseCase,
    ObtenerEPSUseCase,
    ObtenerFondosCesantiasUseCase,
    ObtenerFondosPensionUseCase,
    SeedCatalogosUseCase,
)

# Configuración de Empresa
from .configuracion_use_cases import (
    ActualizarConfiguracionContableUseCase,
    ActualizarConfiguracionEmpresaUseCase,
    ActualizarParametrosAnualesUseCase,
    ConfiguracionEmpresaDTO,
    CrearConfiguracionContableUseCase,
    CrearConfiguracionEmpresaUseCase,
    CrearParametrosAnualesUseCase,
    ObtenerConfiguracionContableUseCase,
    ObtenerConfiguracionEmpresaUseCase,
    ObtenerParametrosAnualesActualesUseCase,
    ObtenerParametrosAnualesUseCase,
    ParametrosAnualesDTO,
    SeedConfiguracionContableUseCase,
)

# Gestión de Empleados
from .empleados_use_cases import (
    ActualizarEmpleadoUseCase,
    CrearEmpleadoUseCase,
    ObtenerEmpleadosActivosUseCase,
    ObtenerEmpleadosUseCase,
    ObtenerEmpleadoUseCase,
    ObtenerHistoricoCargosUseCase,
    ObtenerHistoricoSalariosUseCase,
    RegistrarCambioCargoUseCase,
    RegistrarCambioSalarioUseCase,
    RetirarEmpleadoUseCase,
)

# Gestión de Novedades
from .novedades_use_cases import (
    ActualizarNovedadUseCase,
    CrearNovedadMasivaUseCase,
    CrearNovedadUseCase,
    EliminarNovedadUseCase,
    NovedadDTO,
    ObtenerNovedadesPorEmpleadoUseCase,
    ObtenerNovedadesPorPeriodoUseCase,
)

# Gestión de Períodos
from .periodos_use_cases import (
    AprobarPeriodoUseCase,
    CerrarPeriodoUseCase,
    CrearPeriodoUseCase,
    MarcarPagadoUseCase,
    ObtenerNominasEmpleadosUseCase,
    ObtenerPeriodosUseCase,
    ObtenerPeriodoUseCase,
    ReabrirPeriodoUseCase,
    RecalcularPeriodoUseCase,
)

# Cálculo de Prestaciones Sociales
from .prestaciones_use_cases import (
    CalcularCesantiasUseCase,
    CalcularPrimaNavidadUseCase,
    CalcularPrimaServiciosUseCase,
    CalcularVacacionesUseCase,
    ConsignarCesantiasUseCase,
    GuardarCalculoPrestacionUseCase,
    ObtenerCalculosPrestacionesUseCase,
)

# Generación de Reportes
from .reportes_use_cases import (
    GenerarArchivoAsopagosUseCase,
    GenerarArchivoBancarioUseCase,
    GenerarArchivoPILAUseCase,
    GenerarDesprendibleUseCase,
    GenerarReporteEmpleadosExcelUseCase,
    GenerarReporteResumenUseCase,
)

# Simulación de Retroactivos
from .retroactivos_use_cases import (
    AplicarRetroactivoUseCase,
    AprobarSimulacionRetroactivoUseCase,
    CancelarSimulacionRetroactivoUseCase,
    CrearSimulacionRetroactivoUseCase,
    EjecutarSimulacionRetroactivoUseCase,
    EstadoSimulacion,
    ListarSimulacionesRetroactivoUseCase,
    ObtenerSimulacionRetroactivoUseCase,
)

__all__ = [
    # Cálculo de Nómina
    'CalcularNominaUseCase',
    'ResultadoCalculoNomina',

    # Períodos
    'CrearPeriodoUseCase',
    'ObtenerPeriodosUseCase',
    'ObtenerPeriodoUseCase',
    'AprobarPeriodoUseCase',
    'RecalcularPeriodoUseCase',
    'CerrarPeriodoUseCase',
    'MarcarPagadoUseCase',
    'ObtenerNominasEmpleadosUseCase',
    'ReabrirPeriodoUseCase',

    # Empleados
    'CrearEmpleadoUseCase',
    'ActualizarEmpleadoUseCase',
    'ObtenerEmpleadoUseCase',
    'ObtenerEmpleadosUseCase',
    'RegistrarCambioSalarioUseCase',
    'RegistrarCambioCargoUseCase',
    'ObtenerHistoricoSalariosUseCase',
    'ObtenerHistoricoCargosUseCase',
    'RetirarEmpleadoUseCase',
    'ObtenerEmpleadosActivosUseCase',

    # Novedades
    'CrearNovedadUseCase',
    'ActualizarNovedadUseCase',
    'EliminarNovedadUseCase',
    'ObtenerNovedadesPorEmpleadoUseCase',
    'ObtenerNovedadesPorPeriodoUseCase',
    'CrearNovedadMasivaUseCase',
    'NovedadDTO',

    # Prestaciones
    'CalcularVacacionesUseCase',
    'CalcularPrimaNavidadUseCase',
    'CalcularPrimaServiciosUseCase',
    'CalcularCesantiasUseCase',
    'GuardarCalculoPrestacionUseCase',
    'ConsignarCesantiasUseCase',
    'ObtenerCalculosPrestacionesUseCase',

    # Reportes
    'GenerarDesprendibleUseCase',
    'GenerarArchivoPILAUseCase',
    'GenerarArchivoBancarioUseCase',
    'GenerarArchivoAsopagosUseCase',
    'GenerarReporteResumenUseCase',
    'GenerarReporteEmpleadosExcelUseCase',

    # Retroactivos
    'CrearSimulacionRetroactivoUseCase',
    'EjecutarSimulacionRetroactivoUseCase',
    'ObtenerSimulacionRetroactivoUseCase',
    'ListarSimulacionesRetroactivoUseCase',
    'AprobarSimulacionRetroactivoUseCase',
    'AplicarRetroactivoUseCase',
    'CancelarSimulacionRetroactivoUseCase',
    'EstadoSimulacion',

    # Catálogos
    'ObtenerEPSUseCase',
    'ObtenerFondosPensionUseCase',
    'ObtenerFondosCesantiasUseCase',
    'ObtenerCajasCompensacionUseCase',
    'ObtenerARLUseCase',
    'ObtenerBancosUseCase',
    'SeedCatalogosUseCase',

    # Configuración de Empresa
    'ObtenerConfiguracionEmpresaUseCase',
    'CrearConfiguracionEmpresaUseCase',
    'ActualizarConfiguracionEmpresaUseCase',
    'ConfiguracionEmpresaDTO',
    'ObtenerParametrosAnualesUseCase',
    'ObtenerParametrosAnualesActualesUseCase',
    'CrearParametrosAnualesUseCase',
    'ActualizarParametrosAnualesUseCase',
    'ParametrosAnualesDTO',
    'ObtenerConfiguracionContableUseCase',
    'CrearConfiguracionContableUseCase',
    'ActualizarConfiguracionContableUseCase',
    'SeedConfiguracionContableUseCase',
]
