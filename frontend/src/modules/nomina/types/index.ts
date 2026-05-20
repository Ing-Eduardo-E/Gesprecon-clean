/**
 * Exportaciones de tipos para el módulo de Nómina
 * Sistema de Nómina para entidades públicas colombianas
 */

// ============================================
// Tipos de Empleados
// ============================================
export type {
  PersonaACargo,
  DatosPersonales,
  InformacionContractual,
  InformacionSeguridadSocial,
  InformacionBancaria,
  HistoricoSalario,
  HistoricoCargo,
  TiempoServicio,
  Empleado,
  EmpleadoListItem,
  EmpleadoFilters,
  EmpleadoCreateData,
  CambioSalarioData,
  CambioCargoData,
  RetiroEmpleadoData,
  EPS,
  FondoPension,
  FondoCesantias,
  CajaCompensacion,
  ARL,
  BancoNomina,
  PaginationInfo,
  PaginatedResponse,
  EmpleadoListResponse,
  TipoContrato,
  CategoriaEmpleado,
  EstadoEmpleado,
  TipoSalario,
  NivelRiesgoARL,
  EstadoEmpleadoType,
  HistorialSalario,
  HistorialCargo,
  EmpleadosListResponse,
  Contrato,
  EmpleadoFormData,
  PeriodoNominaFormData,
  NovedadFormData,
} from './empleado.types';

export {
  TIPOS_DOCUMENTO,
  TIPOS_SALARIO,
  NIVELES_RIESGO_ARL,
  ESTADOS_EMPLEADO,
  TIPOS_RETIRO,
} from './empleado.types';

// ============================================
// Tipos de Novedades
// ============================================
export type {
  Novedad,
  NovedadListItem,
  NovedadFilters,
  NovedadCreateData,
  DeduccionFija,
  DeduccionFijaCreateData,
  Prestamo,
  PrestamoCreateData,
  Embargo,
  EmbargoCreateData,
  TipoNovedadType,
  CategoriaNovedad,
  ClasificacionOperativa,
  FrecuenciaNovedad,
  EstadoNovedad,
  TipoDeduccionFija,
  EstadoPrestamo,
  TipoEmbargo,
  EstadoEmbargo,
} from './novedad.types';

export {
  TIPO_NOVEDAD_OPCIONES,
  TIPOS_HORAS_EXTRAS,
  TIPOS_INCAPACIDAD,
  TIPOS_LICENCIA,
  ESTADOS_NOVEDAD,
  TIPOS_DEDUCCION_FIJA,
  TIPOS_EMBARGO,
  ESTADOS_PRESTAMO,
} from './novedad.types';

// ============================================
// Tipos de Nómina y Períodos
// ============================================
export type {
  PeriodoNomina,
  PeriodoNominaListItem,
  PeriodoNominaFilters,
  PeriodoNominaCreateData,
  ResumenPeriodo,
  DetalleDevengado,
  DetalleDeduccion,
  ProvisionPrestacion,
  DevengadosDetalle,
  DeduccionesDetalle,
  AportesPatronalesDetalle,
  ProvisionesDetalle,
  NominaEmpleado,
  NominaEmpleadoListItem,
  ResumenNominaEmpleado,
  CalcularNominaData,
  ConfiguracionNomina,
  ParametrosAnuales,
  DashboardNomina,
  TipoNomina,
  EstadoPeriodo,
  Concepto,
  DetalleNomina,
  ParametrosAnualesLegacy,
  DispersionEmpleado,
  DispersionBancariaResponse,
  ConfirmarPagoNominaData,
  ConfirmarPagoNominaResponse,
} from './nomina.types';

export {
  TIPOS_NOMINA,
  ESTADOS_PERIODO,
  ESTADOS_NOMINA_EMPLEADO,
  MESES,
} from './nomina.types';

// ============================================
// Tipos de Prestaciones Sociales
// ============================================
export type {
  PrestacionSocial,
  PrestacionSocialCalculo,
  LiquidacionPrestaciones,
  ControlVacaciones,
  ControlVacacionesSummary,
  SolicitudVacaciones,
  SolicitudVacacionesListItem,
  SolicitudVacacionesCreateData,
  CompensarVacacionesData,
  DetalleSimulacionRetroactivo,
  SimulacionRetroactivo,
  SimulacionRetroactivoCreateData,
  LiquidarRetroactivoResponse,
  TipoPrestacion,
  EstadoPrestacion,
  TipoLiquidacion,
  TipoLiquidacionIndividual,
  TipoAjusteLiquidacion,
  EstadoLiquidacion,
  TipoAumento,
  EstadoSimulacion,
  EstadoSolicitudVacaciones,
  SaldoAcumuladoPrestacion,
  SaldosPrestacionesEmpleado,
  LiquidacionIndividualCreateData,
  SimulacionPrestacionesResponse,
  ReajustePrestaciones,
  ReajustePrestacionEmpleado,
  ReajustePrestacionLiquidacion,
  EstadoReajustePrestaciones,
  LiquidarReajusteResponse,
} from './prestaciones.types';

export {
  TIPOS_PRESTACION,
  TIPOS_LIQUIDACION,
  ESTADOS_SOLICITUD_VACACIONES,
  TIPOS_AUMENTO,
  MOTIVOS_LIQUIDACION,
} from './prestaciones.types';

// ============================================
// Tipos de Reportes
// ============================================
export type {
  FiltroReporte,
  DatoPILA,
  ReportePILA,
  LineaArchivoBanco,
  ReporteBanco,
  ReporteDesprendible,
  LineaProvision,
  ReporteProvisiones,
  ReporteConsolidado,
  LineaCostoLaboral,
  ReporteCostoLaboral,
  LineaAusentismo,
  ReporteAusentismo,
  LineaHorasExtras,
  ReporteHorasExtras,
  AsientoContable,
  ReporteContabilizacion,
  ResumenReporte,
} from './reportes.types';

export {
  TIPOS_REPORTE,
  FORMATOS_REPORTE,
  BANCOS_FORMATO_ARCHIVO,
} from './reportes.types';

// ============================================
// Tipos de Integración con otros módulos
// ============================================
export type {
  BeneficiarioToEmpleadoData,
  SincronizacionBeneficiarioEmpleado,
  FiltrosBeneficiariosParaEmpleados,
  CrearRPNominaData,
  ValidacionDisponibilidadNomina,
  CrearOPNominaData,
  GenerarAsientoNominaData,
  PlantillaContableNomina,
  ConciliacionNominaContable,
  FlujoLiquidacionNomina,
  ConfiguracionIntegracionNomina,
  ResultadoIntegracion,
  TipoEventoIntegracion,
  EventoIntegracion,
} from './integration.types';

// Entidades de seguridad social enriquecidas (con código PILA, NIT, regional)
export type {
  EntidadSeguridadSocialBase,
  EPSEntity,
  AFPEntity,
  FondoCesantiasEntity,
  CajaCompensacionEntity,
  ARLEntity,
  EntidadSelectOption,
  TipoRegimenEPS,
  TipoAFP,
  TipoARL,
} from './entidadesSeguridadSocial.types';

// ============================================
// Tipos de Nómina Electrónica DIAN
// ============================================
export type {
  EstadoDIAN,
  TipoDocumentoNE,
  AmbienteNE,
  ProveedorNE,
  DocumentoNEListItem,
  DocumentoNEDetail,
  EmpleadoDocumentoNE,
  PeriodoDocumentoNE,
  ConfigNominaElectronica,
  ConfigNEUpdateData,
  ResultadoGeneracion,
  ResultadoEnvio,
  ResumenGeneracion,
  ResumenEnvio,
  EstadisticasNE,
  ValidacionConfig,
  DocumentoNEFilters,
  PaginatedDocumentosNE,
} from './nominaElectronica.types';

export {
  ESTADOS_DIAN,
  TIPOS_DOCUMENTO_NE,
  AMBIENTES_NE,
  PROVEEDORES_NE,
  getEstadoDIANColor,
  getEstadoDIANVariant,
} from './nominaElectronica.types';