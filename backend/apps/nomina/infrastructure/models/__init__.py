"""
Modelos del Módulo de Nómina - Sector Público Colombiano
Réplica exacta del schema de temp_nomina_repo adaptado a Django
"""

from .ajuste_cdp import (
    AjusteCDP,
    EstadoAjusteCDP,
    TipoAjusteCDP,
)
from .alertas import Alerta
from .auditoria import AuditLog
from .catalogos import (
    ARL,
    EPS,
    Banco,
    BancoNomina,
    CajaCompensacion,
    Festivo,
    FondoCesantias,
    FondoPension,
    TipoNovedad,
)
from .cdp_anual import (
    CDPNominaAnual,
    EstadoCDPAnual,
    TipoApropiacionCDP,
)
from .cdp_anual_detalle import CDPNominaAnualDetalle
from .configuracion import (
    AuditoriaCalculo,
    CompanyConfig,
    ConfiguracionContable,
    ConfiguracionNomina,
    ParametrosAnuales,
    RangoRetencion,
    TablaRetencion,
)
from .configuracion_rubros import (
    ConfiguracionRubroNomina,
    GrupoGasto,
)
from .empleados import (
    Empleado,
    EmpleadoDocumento,
    HistoricoCargo,
    HistoricoCentroCostos,
    HistoricoSalario,
)
from .estado_preparacion import (
    EstadoPreparacionNomina,
    PasoPreparacion,
)
from .licencia import (
    EstadoLicencia,
    FuentePago,
    LicenciaEmpleado,
    TipoLicencia,
)
from .liquidacion_contrato import LiquidacionContrato
from .nomina import (
    NominaEmpleado,
    PeriodoNomina,
)
from .nomina_electronica import (
    ConfigNominaElectronica,
    ConsecutivoNominaElectronica,
    DocumentoNominaElectronica,
)
from .novedades import (
    DeduccionFija,
    Embargo,
    Novedad,
    Prestamo,
)
from .op_mensual import (
    EstadoOPMensual,
    OPMensual,
)
from .parametro_nomina import ParametroNomina
from .prestaciones import (
    CalculoPrestacion,
    CompensacionVacaciones,
    ControlVacaciones,
    DetalleCalculoPrestacion,
    FactorSalarial,
    HistorialFondoCesantias,
    LiquidacionPrestaciones,
    Prestacion,
    PrestacionesSociales,
    PrestacionFactor,
    SolicitudVacaciones,
)
from .propuesta_cdp_anual import (
    EstadoPropuestaCDP,
    PropuestaCDPAnual,
    TipoCDPAnual,
)
from .punto_integracion_contable import (
    PuntoIntegracionContable,
)
from .reembolso import (
    DetalleReembolso,
    DocumentoReembolso,
    EstadoDetalleReembolso,
    EstadoDocumentoReembolso,
    TipoReembolso,
)
from .retroactivos import (
    DetalleRetroactivo,
    LiquidacionRetroactivo,
    ReajustePrestaciones,
    Retroactivo,
    SimulacionRetroactivo,
)
from .rp_mensual import (
    EstadoRPMensual,
    RPNominaMensual,
    TipoRPMensual,
)
from .rp_mensual_detalle import RPNominaMensualDetalle
from .rp_planilla_pila import (
    EstadoRPPlanilla,
    RPPlanillaPILA,
    TipoPlanillaPILA,
)
from .vinculo_rubro import (
    ConceptoNominaEnum,
    VinculoRubroNomina,
)

__all__ = [
    # Catálogos
    'EPS',
    'FondoPension',
    'FondoCesantias',
    'CajaCompensacion',
    'Banco',
    'BancoNomina',
    'ARL',
    'Festivo',
    # Configuración
    'CompanyConfig',
    'ConfiguracionNomina',
    'ParametrosAnuales',
    'TablaRetencion',
    'RangoRetencion',
    'ConfiguracionContable',
    'AuditoriaCalculo',
    'TipoNovedad',
    # Empleados
    'Empleado',
    'HistoricoSalario',
    'HistoricoCargo',
    'HistoricoCentroCostos',
    'EmpleadoDocumento',
    # Novedades
    'Novedad',
    'DeduccionFija',
    'Prestamo',
    'Embargo',
    # Nómina
    'PeriodoNomina',
    'NominaEmpleado',
    # Retroactivos
    'Retroactivo',
    'SimulacionRetroactivo',
    'DetalleRetroactivo',
    'LiquidacionRetroactivo',
    'ReajustePrestaciones',
    # Liquidación
    'LiquidacionContrato',
    # Prestaciones
    'PrestacionesSociales',
    'Prestacion',
    'FactorSalarial',
    'PrestacionFactor',
    'CalculoPrestacion',
    'DetalleCalculoPrestacion',
    'HistorialFondoCesantias',
    'CompensacionVacaciones',
    'LiquidacionPrestaciones',
    'SolicitudVacaciones',
    'ControlVacaciones',
    # Alertas
    'Alerta',
    # Nómina Electrónica
    'DocumentoNominaElectronica',
    'ConsecutivoNominaElectronica',
    'ConfigNominaElectronica',
    # Auditoría
    'AuditLog',
    # Configuración de Rubros para Integración Presupuestal
    'GrupoGasto',
    'ConfiguracionRubroNomina',
    # ========================================
    # MODELOS COMPLEMENTARIOS: FLUJO PRESUPUESTAL ANUAL
    # ========================================
    # CDPs Anuales
    'CDPNominaAnual',
    'TipoApropiacionCDP',
    'EstadoCDPAnual',
    # RPs Mensuales
    'RPNominaMensual',
    'TipoRPMensual',
    'EstadoRPMensual',
    # OPs Mensuales
    'OPMensual',
    'EstadoOPMensual',
    # ========================================
    # MODELOS DE CONTROL Y VALIDACIÓN: BANDERAS DE PASOS PREVIOS
    # ========================================
    # Estado de Preparación
    'EstadoPreparacionNomina',
    'PasoPreparacion',
    # Parámetros Generales
    'ParametroNomina',
    # Vínculos Rubros
    'VinculoRubroNomina',
    'ConceptoNominaEnum',
    # ========================================
    # MODELOS DE LICENCIAS CON IMPACTO PRESUPUESTAL
    # ========================================
    # Licencias
    'LicenciaEmpleado',
    'TipoLicencia',
    'FuentePago',
    'EstadoLicencia',
    # Reembolsos
    'DocumentoReembolso',
    'DetalleReembolso',
    'TipoReembolso',
    'EstadoDocumentoReembolso',
    'EstadoDetalleReembolso',
    # ========================================
    # MODELOS DE GENERACIÓN AUTOMÁTICA: PROPUESTAS CDP ANUAL
    # ========================================
    # Propuestas de CDP
    'PropuestaCDPAnual',
    'TipoCDPAnual',
    'EstadoPropuestaCDP',
    # ========================================
    # MODELOS DE INTEGRACIÓN CONTABLE (PREPARACIÓN)
    # ========================================
    # Puntos de Integración Contable
    'PuntoIntegracionContable',
    # ========================================
    # MODELOS COMPLEMENTARIOS: GRANULARIDAD PRESUPUESTAL
    # ========================================
    # Detalle CDP por Centro de Costos (tabla normalizada)
    'CDPNominaAnualDetalle',
    # Detalle RP por Empleado (trazabilidad individual sin RP individual)
    'RPNominaMensualDetalle',
    # Ajustes (adiciones/reducciones) al CDP Anual con historial
    'AjusteCDP',
    'TipoAjusteCDP',
    'EstadoAjusteCDP',
    # RPs para planillas PILA (salud, pensión, ARL, parafiscales)
    'RPPlanillaPILA',
    'TipoPlanillaPILA',
    'EstadoRPPlanilla',
]
