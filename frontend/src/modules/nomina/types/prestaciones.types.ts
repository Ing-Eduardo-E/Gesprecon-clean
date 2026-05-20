/**
 * Tipos para el módulo de Nómina - Prestaciones Sociales
 * Alineados con los modelos de Django y la API REST
 * 
 * Sistema de Nómina para entidades públicas colombianas
 * Decreto 1045/1978 - Régimen de prestaciones sociales
 */

// ============================================
// TIPOS: Prestaciones Sociales
// ============================================

export type TipoPrestacion = 'cesantias' | 'intereses_cesantias' | 'prima_servicios' | 'vacaciones';
export type EstadoPrestacion = 'provisionado' | 'liquidado' | 'pagado' | 'consignado';

export interface PrestacionSocial {
  id: number;
  empresa_id: number;
  empleado_id: number;
  empleado_nombre?: string;
  tipo_prestacion: TipoPrestacion;
  anio: number;
  semestre?: number;
  fecha_corte: string;
  dias_trabajados: number;
  base_liquidacion: number;
  factor_liquidacion: number;
  valor_causado: number;
  valor_pagado: number;
  saldo: number;
  fecha_liquidacion?: string;
  fecha_pago?: string;
  estado: EstadoPrestacion;
  observaciones?: string;
  created_at?: string;
  updated_at?: string;
}

export interface PrestacionSocialCalculo {
  tipo_prestacion: string;
  base_calculo: number;
  dias_trabajados: number;
  factor: number;
  valor_calculado: number;
  valor_acumulado: number;
  fecha_desde: string;
  fecha_hasta: string;
}

// ============================================
// TIPOS: Liquidación de Prestaciones
// ============================================

export type TipoLiquidacion = 'parcial' | 'definitiva' | 'por_periodo_activo' | 'retiro';
export type TipoLiquidacionIndividual = 'por_periodo_activo' | 'definitiva';
export type TipoAjusteLiquidacion = 'inicial' | 'complemento' | 'retroactivo' | 'anulacion_parcial';
export type EstadoLiquidacion = 'borrador' | 'aprobada' | 'en_pago' | 'pagada' | 'anulada';

export interface LiquidacionPrestaciones {
  id: number;
  empresa_id?: number;
  empleado_id: number;
  empleado_nombre?: string;
  empleado_documento?: string;
  tipo: TipoLiquidacion;
  tipo_nombre?: string;
  tipo_ajuste?: TipoAjusteLiquidacion;
  fecha_inicio: string;
  fecha_fin: string;
  fecha_liquidacion: string;
  fecha_procesamiento?: string;
  motivo_retiro?: string;
  // Valores prestacionales
  cesantias: number;
  intereses_cesantias: number;
  prima_servicios: number;
  prima_navidad: number;
  prima_vacaciones: number;
  vacaciones: number;
  bonificacion_recreacion: number;
  bonificacion_servicios: number;
  // Totales
  total_bruto: number;
  deducciones: number;
  total_neto: number;
  // Estado y trazabilidad
  estado: EstadoLiquidacion;
  observaciones?: string;
  liquidacion_origen_id?: number;
  // Snapshot del cálculo (disponible en liquidaciones creadas con la versión actual)
  desglose_calculo?: Record<string, unknown> | null;
  created_at?: string;
  updated_at?: string;
}

// LiquidacionIndividualCreateData se usa en lugar de este tipo genérico

// ============================================
// TIPOS: Control de Vacaciones
// ============================================

export interface ControlVacaciones {
  id: number;
  empresa_id: number;
  empleado_id: number;
  empleado_nombre?: string;
  empleado_documento?: string;
  fecha_ingreso: string;
  fecha_corte: string;
  // Periodos
  periodos_causados: number;
  ultimo_periodo_causado?: string;
  proximo_periodo?: string;
  // Días
  dias_derecho_total: number;
  dias_disfrutados: number;
  dias_compensados: number;
  dias_pendientes: number;
  dias_disponibles: number;
  // Valores
  valor_dia_vacacion: number;
  provision_acumulada: number;
  // Estado
  tiene_solicitud_pendiente: boolean;
  solicitud_pendiente_id?: number;
  observaciones?: string;
  updated_at?: string;
}

export interface ControlVacacionesSummary {
  empleado_id: number;
  empleado_nombre: string;
  dias_pendientes: number;
  dias_disponibles: number;
  tiene_solicitud: boolean;
}

// ============================================
// TIPOS: Solicitudes de Vacaciones
// ============================================

export type EstadoSolicitudVacaciones = 'pendiente' | 'aprobada' | 'rechazada' | 'disfrutada' | 'cancelada';

export interface SolicitudVacaciones {
  id: number;
  empresa_id: number;
  empleado_id: number;
  empleado_nombre?: string;
  empleado_documento?: string;
  empleado_cargo?: string;
  empleado_dependencia?: string;
  periodo_id?: number;
  periodo_codigo?: string;
  fecha_solicitud: string;
  fecha_inicio: string;
  fecha_fin: string;
  fecha_reintegro: string;
  dias_solicitados: number;
  dias_habiles: number;
  dias_compensados_dinero: number;
  periodo_causacion_inicio?: string;
  periodo_causacion_fin?: string;
  incluye_prima_vacaciones: boolean;
  // Valores
  valor_vacaciones?: number;
  valor_prima_vacaciones?: number;
  valor_compensacion?: number;
  valor_total?: number;
  // Estado
  estado: EstadoSolicitudVacaciones;
  aprobado_por?: string;
  fecha_aprobacion?: string;
  rechazado_por?: string;
  fecha_rechazo?: string;
  motivo_rechazo?: string;
  observaciones?: string;
  // Control
  control_vacaciones_id?: number;
  dias_antes_solicitud: number;
  dias_disponibles_al_solicitar: number;
  created_at?: string;
  updated_at?: string;
}

export interface SolicitudVacacionesListItem {
  id: number;
  empleado_id: number;
  empleado_nombre: string;
  empleado_cargo: string;
  empleado_dependencia?: string;
  fecha_solicitud: string;
  fecha_inicio: string;
  fecha_fin: string;
  dias_solicitados: number;
  estado: string;
}

export interface SolicitudVacacionesCreateData {
  empresa_id: number;
  empleado_id: number;
  fecha_inicio: string;
  fecha_fin: string;
  dias_compensados_dinero?: number;
  periodo_causacion_inicio?: string;
  periodo_causacion_fin?: string;
  incluye_prima_vacaciones?: boolean;
  observaciones?: string;
}

export interface CompensarVacacionesData {
  dias_a_compensar: number;
  motivo: string;
}

// ============================================
// TIPOS: Retroactivos
// ============================================

export type TipoAumento = 'porcentaje_uniforme' | 'aumento_smlmv' | 'nivelacion';
export type EstadoSimulacion =
  | 'borrador'
  | 'simulando'
  | 'simulado'
  | 'revision'
  | 'aprobado'
  | 'aplicando'
  | 'aplicado'
  | 'cancelado'
  | 'error';

export interface DetalleSimulacionRetroactivo {
  id: number;
  empleado_id: number;
  empleado_codigo: string;
  empleado_nombre: string;
  salario_anterior: number;
  salario_nuevo: number;
  diferencia_mensual: number;
  meses_afectados: number;
  meses_retroactivo: number;
  total_retroactivo: number;
  diferencia_seguridad_social: number;
  diferencia_provisiones: number;
  diferencia_auxilio_transporte: number;
  diferencia_subsidio_alimentacion: number;
  diferencia_auxilio_conectividad: number;
  aporte_salud: number;
  aporte_pension: number;
  aporte_arl: number;
  total_bruto: number;
  total_deducciones: number;
  total_neto: number;
  aplicado: boolean;
  fecha_aplicacion?: string;
  // Deducciones del empleado (desglosadas)
  deduccion_salud: number;
  deduccion_pension: number;
  fsp_solidaridad: number;
  fsp_subsistencia: number;
  // Aportes patronales (sector público)
  aporte_salud_patronal: number;
  aporte_pension_patronal: number;
  aporte_arl: number;
  aporte_caja: number;
  aporte_icbf: number;
  aporte_sena: number;
  aporte_esap: number;
  aporte_men: number;
  total_aportes_patronales: number;
}

export interface SimulacionRetroactivo {
  id: number;
  empresa_id: number;
  nombre: string;
  descripcion: string;
  tipo_aumento: TipoAumento;
  porcentaje_aumento?: number;
  nuevo_smlmv?: number;
  nuevo_auxilio_transporte?: number;
  porcentaje_auxilio_transporte?: number;
  porcentaje_subsidio_alimentacion?: number;
  porcentaje_auxilio_conectividad?: number;
  numero_decreto?: string;
  fecha_decreto?: string;
  fecha_desde: string;
  fecha_hasta: string;
  fecha_vigencia?: string;
  valor_anterior?: number;
  valor_nuevo?: number;
  incluir_retirados: boolean;
  empleados_ids?: number[];
  cantidad_empleados: number;
  total_empleados: number;
  meses_retroactivo: number;
  total_diferencia: number;
  total_aportes: number;
  total_retroactivo: number;
  // Estado
  estado: EstadoSimulacion;
  notas?: string;
  periodo_aplicacion_id?: number;
  // Documentos presupuestales TP1 (Servicios Personales)
  cdp_numero?: string;
  rp_numero?: string;
  op_numero?: string;
  pp_numero?: string;
  // Documentos presupuestales TP2 (Aportes Patronales)
  cdp_patronal_numero?: string;
  rp_patronal_numero?: string;
  op_patronal_numero?: string;
  pp_patronal_numero?: string;
  // Comprobante de Egreso
  ce_numero?: number | null;
  ce_id?: number | null;
  // Totales adicionales
  total_deducciones_empleado?: number;
  // Fechas
  fecha_simulacion?: string;
  fecha_ejecucion?: string;
  fecha_aprobacion?: string;
  fecha_aplicacion?: string;
  created_at?: string;
  updated_at?: string;
  // Detalle (solo en detail endpoint)
  detalles?: DetalleSimulacionRetroactivo[];
}

export interface SimulacionRetroactivoCreateData {
  nombre: string;
  descripcion?: string;
  tipo_aumento: TipoAumento;
  porcentaje_aumento?: number;
  nuevo_smlmv?: number;
  nuevo_auxilio_transporte?: number;
  porcentaje_auxilio_transporte?: number;
  porcentaje_subsidio_alimentacion?: number;
  porcentaje_auxilio_conectividad?: number;
  numero_decreto?: string;
  fecha_decreto?: string;
  fecha_desde: string;
  fecha_hasta?: string;
  incluir_retirados?: boolean;
  empleado_ids?: number[];
}

export interface LiquidarRetroactivoResponse {
  mensaje: string;
  simulacion_id: number;
  estado: string;
  resultado_aplicacion: {
    empleados_actualizados: number;
  };
  documentos_presupuestales: {
    cdp: string | null;
    rp: string | null;
    op: string | null;
    pp: string | null;
    comprobante_egreso: string | null;
    cdp_patronal: string | null;
    rp_patronal: string | null;
    op_patronal: string | null;
    pp_patronal: string | null;
  };
  advertencias: string[];
  parametros_actualizados?: Record<string, { anterior: number; nuevo: number }>;
}

// ============================================
// TIPOS: Liquidación Individual de Prestaciones
// ============================================

export interface SaldoAcumuladoPrestacion {
  acumulado: number;
  ultimo_pago: string | null;
}

export interface SaldosPrestacionesEmpleado {
  empleado_id: number;
  fecha_ingreso: string;
  prima_vacaciones: SaldoAcumuladoPrestacion;
  bonificacion_servicios: SaldoAcumuladoPrestacion;
  bonificacion_recreacion: SaldoAcumuladoPrestacion;
  vacaciones: { dias_pendientes: number; ultimo_pago: string | null };
  // Solo en definitiva
  prima_servicios?: SaldoAcumuladoPrestacion;
  prima_navidad?: SaldoAcumuladoPrestacion;
  cesantias?: SaldoAcumuladoPrestacion;
  intereses_cesantias?: SaldoAcumuladoPrestacion;
}

export interface LiquidacionIndividualCreateData {
  empleado_id: number;
  tipo_liquidacion: TipoLiquidacionIndividual;
  fecha_corte?: string;           // si por_periodo_activo
  fecha_retiro?: string;          // si definitiva
  motivo_retiro?: string;         // si definitiva
  incluir_prima_vacaciones: boolean;
  incluir_bonificacion_servicios: boolean;
  incluir_bonificacion_recreacion: boolean;
  incluir_vacaciones: boolean;
  indemnizar_vacaciones: boolean;
  incluir_prima_servicios?: boolean;
  incluir_prima_navidad?: boolean;
  incluir_cesantias?: boolean;
  incluir_intereses_cesantias?: boolean;
  observaciones?: string;
}

export interface DesglosePrestacion {
  dias?: number;
  dias_trabajados?: number;
  dias_proporcionales?: number;
  dias_por_anio?: number;
  tipo_liquidacion?: string;
  base_calculo?: number;
  salario_base?: number;
  cesantias_base?: number;
  componentes?: Record<string, number>;
  porcentaje?: number;
  nivel_salarial?: 'alto' | 'bajo';
  umbral?: number;
  tasa_anual?: string;
  formula: string;
  norma: string;
}

export interface SimulacionPrestacionesResponse {
  empleado_id: number;
  tipo_liquidacion: string;
  fecha_inicio: string;
  fecha_fin: string;
  salario_base: number;
  prima_vacaciones: number;
  bonificacion_servicios: number;
  bonificacion_recreacion: number;
  vacaciones: number;
  prima_servicios: number;
  prima_navidad: number;
  cesantias: number;
  intereses_cesantias: number;
  total_bruto: number;
  deducciones: number;
  total_neto: number;
  desglose?: Partial<Record<
    'prima_vacaciones' | 'bonificacion_servicios' | 'bonificacion_recreacion' |
    'vacaciones' | 'prima_servicios' | 'prima_navidad' | 'cesantias' | 'intereses_cesantias',
    DesglosePrestacion
  >>;
}

// ============================================
// CONSTANTES: Opciones de Formularios
// ============================================

export const TIPOS_PRESTACION = [
  { value: 'cesantias', label: 'Cesantías' },
  { value: 'intereses_cesantias', label: 'Intereses de Cesantías' },
  { value: 'prima_servicios', label: 'Prima de Servicios' },
  { value: 'vacaciones', label: 'Vacaciones' },
] as const;

export const TIPOS_LIQUIDACION = [
  { value: 'parcial', label: 'Liquidación Parcial' },
  { value: 'definitiva', label: 'Liquidación Definitiva' },
  { value: 'anticipo', label: 'Anticipo' },
] as const;

export const ESTADOS_SOLICITUD_VACACIONES = [
  { value: 'pendiente', label: 'Pendiente' },
  { value: 'aprobada', label: 'Aprobada' },
  { value: 'rechazada', label: 'Rechazada' },
  { value: 'disfrutada', label: 'Disfrutada' },
  { value: 'cancelada', label: 'Cancelada' },
] as const;

export const TIPOS_AUMENTO = [
  { value: 'porcentaje_uniforme', label: 'Porcentaje Uniforme' },
  { value: 'aumento_smlmv', label: 'Aumento por SMLMV' },
  { value: 'nivelacion', label: 'Nivelación Salarial' },
] as const;

export const MOTIVOS_LIQUIDACION = [
  { value: 'retiro', label: 'Retiro del Empleado' },
  { value: 'fin_contrato', label: 'Fin de Contrato' },
  { value: 'cambio_modalidad', label: 'Cambio de Modalidad' },
  { value: 'pension', label: 'Pensión' },
  { value: 'fallecimiento', label: 'Fallecimiento' },
  { value: 'corte_anual', label: 'Corte Anual' },
  { value: 'anticipo', label: 'Anticipo' },
] as const;

// ============================================
// TIPOS: Reajuste de Prestaciones por Retroactivo
// ============================================

export interface ReajustePrestacionLiquidacion {
  // Trazabilidad de origen
  fuente?: 'individual' | 'colectivo';
  // Fuente individual (LiquidacionPrestaciones)
  liquidacion_id?: number;
  tipo_ajuste_original?: string;
  // Fuente colectiva (NominaEmpleado en PeriodoNomina)
  nomina_empleado_id?: number;
  periodo_id?: number;
  periodo_codigo?: string;
  tipo_periodo?: string;
  // Campos comunes
  tipo: string;
  fecha_inicio: string;
  fecha_fin: string;
  reajuste_cesantias: string;
  reajuste_intereses_cesantias: string;
  reajuste_prima_servicios: string;
  reajuste_prima_navidad: string;
  reajuste_prima_vacaciones: string;
  reajuste_vacaciones: string;
  reajuste_bonificacion_recreacion: string;
  reajuste_bonificacion_servicios: string;
  reajuste_total: string;
}

export interface ReajustePrestacionEmpleado {
  empleado_id: number;
  empleado_codigo: string;
  empleado_nombre: string;
  salario_anterior: string;
  salario_nuevo: string;
  diferencia_mensual: string;
  liquidaciones: ReajustePrestacionLiquidacion[];
  reajuste_total_empleado: string;
}

export type EstadoReajustePrestaciones = 'calculado' | 'liquidado' | 'cancelado';

export interface ReajustePrestaciones {
  id: number;
  estado: EstadoReajustePrestaciones;
  total_reajuste: string;
  total_empleados: number;
  detalle_empleados: ReajustePrestacionEmpleado[];
  liquidaciones_generadas_ids: number[];
  fecha_calculo: string;
  fecha_liquidacion: string | null;
}

export interface LiquidarReajusteResponse {
  mensaje: string;
  liquidaciones_generadas: number;
  liquidaciones_ids: number[];
  total_reajuste: string;
  advertencias: string[];
}
