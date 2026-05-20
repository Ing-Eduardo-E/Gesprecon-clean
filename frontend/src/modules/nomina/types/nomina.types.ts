/**
 * Tipos para el módulo de Nómina - Períodos y Liquidación
 * Alineados con los modelos de Django y la API REST
 * 
 * Sistema de Nómina para entidades públicas colombianas
 * Decreto 1045/1978, Decreto 330/2018, Decreto 473/2022
 */

// ============================================
// TIPOS: Períodos de Nómina
// ============================================

export type TipoNomina = 'mensual' | 'quincenal' | 'decadal' | 'semanal' | 'liquidacion';
export type EstadoPeriodo = 'borrador' | 'calculado' | 'aprobado' | 'cerrado' | 'anulado';

export interface PeriodoNomina {
  id: number;
  empresa_id: number;
  codigo: string;
  tipo_periodo: TipoNomina;
  descripcion?: string;
  anio: number;
  mes: number;
  mes_nombre?: string;
  quincena?: number;
  fecha_inicio: string;
  fecha_fin: string;
  fecha_pago?: string;
  dias_periodo: number;
  dias_habiles: number;
  dias_festivos: number;
  // Parámetros legales
  smlmv: number;
  auxilio_transporte: number;
  uvt: number;
  // Totales
  total_devengados?: number;
  total_deducciones?: number;
  total_neto_pagar?: number;
  total_aportes_empleador?: number;
  total_provisiones?: number;
  // Estado y auditoría
  estado: EstadoPeriodo;
  fecha_calculo?: string;
  fecha_aprobacion?: string;
  fecha_cierre?: string;
  calculado_por?: string;
  aprobado_por?: string;
  cerrado_por?: string;
  notas?: string;
  total_empleados?: number;
  created_at?: string;
  updated_at?: string;
  // Planilla PILA — pago diferido
  planilla_pago_diferido?: boolean;
  fecha_pago_planilla?: string | null;
}

export interface PeriodoNominaListItem {
  id: number;
  codigo: string;
  tipo_periodo: string;
  descripcion?: string;
  anio: number;
  mes: number;
  mes_nombre?: string;
  fecha_inicio: string;
  fecha_fin: string;
  fecha_pago?: string;
  total_empleados: number;
  total_neto_pagar?: number;
  estado: string;
}

export interface PeriodoNominaFilters {
  anio?: number;
  mes?: number;
  estado?: EstadoPeriodo;
  tipo?: TipoNomina;
  page?: number;
  page_size?: number;
}

export interface PeriodoNominaCreateData {
  empresa_id: number;
  tipo_periodo: TipoNomina;
  anio: number;
  mes: number;
  quincena?: number;
  descripcion?: string;
  fecha_inicio: string;
  fecha_fin: string;
  fecha_pago?: string;
  dias_habiles?: number;
  dias_festivos?: number;
  notas?: string;
}

// ============================================
// TIPOS: Confirmar Pago de Nómina
// ============================================

export interface DispersionEmpleado {
  cedula: string;
  nombre: string;
  banco: string;
  tipo_cuenta: string;
  numero_cuenta: string;
  neto_pagar: number;
}

export interface DispersionBancariaResponse {
  periodo_id: number;
  periodo_codigo: string;
  total_empleados: number;
  total_neto: number;
  empleados: DispersionEmpleado[];
}

export interface ConfirmarPagoNominaData {
  fecha_pago?: string;
  medio_pago?: string;
  numero_comprobante?: string;
  observaciones?: string;
}

export interface ConfirmarPagoNominaResponse {
  confirmados: string[];
  errores: string[];
  fecha_pago: string;
  mensaje: string;
}

export interface ResumenPeriodo {
  periodo_id: number;
  codigo: string;
  tipo_nomina: string;
  estado: string;
  total_empleados: number;
  total_devengados: number;
  total_deducciones: number;
  total_neto: number;
  total_aportes_empleador: number;
  costo_total: number;
  empleados_por_estado: {
    pendiente: number;
    calculado: number;
    aprobado: number;
    pagado: number;
  };
}

// ============================================
// TIPOS: Nómina por Empleado
// ============================================

export interface DetalleDevengado {
  id: number;
  concepto_id?: number;
  concepto_codigo: string;
  concepto_nombre: string;
  tipo_concepto: string;
  cantidad?: number;
  unidad?: string;
  valor_unidad?: number;
  valor: number;
  factor?: number;
  base_calculo?: number;
  dias?: number;
  horas?: number;
  es_constitutivo_salario: boolean;
  es_base_seguridad_social: boolean;
  es_base_retencion: boolean;
  es_base_parafiscales: boolean;
  referencia?: string;
  observaciones?: string;
}

export interface DetalleDeduccion {
  id: number;
  concepto_id?: number;
  concepto_codigo: string;
  concepto_nombre: string;
  tipo_concepto: string;
  porcentaje?: number;
  base_calculo?: number;
  valor: number;
  cuota_numero?: number;
  total_cuotas?: number;
  saldo_pendiente?: number;
  tercero_id?: number;
  tercero_nombre?: string;
  referencia?: string;
  observaciones?: string;
}

export interface ProvisionPrestacion {
  id: number;
  tipo_prestacion: string;
  base_calculo: number;
  factor: number;
  dias_acumulados: number;
  valor_provision: number;
  valor_acumulado: number;
}

// Estructuras devueltas por NominaEmpleadoDetailSerializer
export interface DevengadosDetalle {
  sueldo: number;
  auxilio_transporte: number;
  auxilio_alimentacion: number;
  horas_extras: {
    diurnas: number;
    nocturnas: number;
    diurnas_festivas: number;
    nocturnas_festivas: number;
  };
  recargos: {
    nocturno: number;
    nocturno_festivo: number;
    dominical_festivo: number;
  };
  bonificaciones: number;
  comisiones: number;
  viaticos: number;
  otros: number;
  incapacidades: number;
  licencias_remuneradas: number;
  vacaciones: number;
  primas: {
    servicios: number;
    navidad: number;
    tecnica: number;
    vacaciones: number;
  };
  total: number;
}

export interface DeduccionesDetalle {
  salud: number;
  pension: number;
  fsp_solidaridad: number;
  fsp_subsistencia: number;
  retencion_fuente: number;
  aporte_voluntario_pension: number;
  aporte_afc: number;
  libranzas: number;
  prestamos: number;
  anticipos: number;
  embargos: number;
  sindicato: number;
  cooperativa: number;
  fondo_empleados: number;
  otros: number;
  total: number;
}

export interface AportesPatronalesDetalle {
  salud: number;
  pension: number;
  arl: number;
  caja_compensacion: number;
  icbf: number;
  sena: number;
  total: number;
}

export interface ProvisionesDetalle {
  cesantias: number;
  intereses_cesantias: number;
  prima_servicios: number;
  vacaciones: number;
  prima_navidad: number;
  total: number;
}

export interface NominaEmpleado {
  id: number;
  periodo_id: number;
  periodo_codigo?: string;
  empleado_id: number;
  empleado_nombre?: string;
  empleado_documento?: string;
  // Datos empleado
  tipo_documento: string;
  numero_documento: string;
  primer_nombre: string;
  segundo_nombre?: string;
  primer_apellido: string;
  segundo_apellido?: string;
  cargo: string;
  dependencia?: string;
  centro_costo?: string;
  tipo_contrato: string;
  tipo_cotizante: string;
  subtipo_cotizante?: string;
  salario_basico: number;
  salario_base?: number;
  tipo_salario: string;
  nivel_riesgo_arl: string;
  fecha_ingreso: string;
  // Días trabajados
  dias_trabajados: number;
  dias_incapacidad: number;
  dias_licencia: number;
  dias_vacaciones: number;
  dias_ausencia: number;
  // Entidades seguridad social
  eps_codigo?: string;
  eps_nombre?: string;
  fondo_pension_codigo?: string;
  fondo_pension_nombre?: string;
  fondo_cesantias_codigo?: string;
  fondo_cesantias_nombre?: string;
  caja_compensacion_codigo?: string;
  caja_compensacion_nombre?: string;
  arl_codigo?: string;
  arl_nombre?: string;
  banco_codigo?: string;
  banco_nombre?: string;
  tipo_cuenta?: string;
  numero_cuenta?: string;
  // IBCs
  ibc_salud: number;
  ibc_pension: number;
  ibc_riesgos: number;
  ibc_parafiscales: number;
  // Totales
  total_devengado: number;
  total_devengados?: number;
  total_deducido: number;
  total_deducciones?: number;
  neto_pagar: number;
  total_aportes_patronales?: number;
  total_provisiones?: number;
  costo_total_empleado?: number;
  // Retención en la fuente
  retencion_fuente?: number;
  base_retencion?: number;
  // Aportes empleado
  aporte_salud_empleado?: number;
  aporte_pension_empleado?: number;
  aporte_fsp_empleado?: number;
  aporte_fsp_solidaridad?: number;
  aporte_fsp_subsistencia?: number;
  // Aportes empleador
  aporte_salud_empleador?: number;
  aporte_pension_empleador?: number;
  aporte_riesgos?: number;
  aporte_sena?: number;
  aporte_icbf?: number;
  aporte_caja?: number;
  // Provisiones
  provision_cesantias?: number;
  provision_intereses_cesantias?: number;
  provision_prima?: number;
  provision_vacaciones?: number;
  // Estado
  estado: 'pendiente' | 'calculado' | 'aprobado' | 'pagado' | 'anulado';
  fecha_calculo?: string;
  calculado_por?: string;
  notas?: string;
  // Detalles (en vista detallada - estructura del NominaEmpleadoDetailSerializer)
  devengados?: DevengadosDetalle;
  deducciones?: DeduccionesDetalle;
  aportes_patronales?: AportesPatronalesDetalle;
  provisiones?: ProvisionesDetalle;
  resumen?: ResumenNominaEmpleado;
  created_at?: string;
  updated_at?: string;
}

export interface NominaEmpleadoListItem {
  id: number;
  periodo_id?: number;
  periodo_codigo?: string;
  tipo_periodo?: string;
  empleado_id: number;
  empleado_nombre: string;
  empleado_documento: string;
  cargo: string;
  dependencia?: string;
  salario_basico: number;
  dias_trabajados: number;
  total_devengado: number;
  total_deducido: number;
  neto_pagar: number;
  estado: string;
}

export interface ResumenNominaEmpleado {
  devengados: {
    total: number;
    detalle: { concepto: string; valor: number }[];
  };
  deducciones: {
    total: number;
    detalle: { concepto: string; valor: number }[];
  };
  aportes_empleador: {
    salud: number;
    pension: number;
    riesgos: number;
    sena: number;
    icbf: number;
    caja: number;
    total: number;
  };
  provisiones: {
    cesantias: number;
    intereses_cesantias: number;
    prima: number;
    vacaciones: number;
    total: number;
  };
  neto_pagar: number;
  costo_total_empleador: number;
}

export interface CalcularNominaData {
  empleado_ids?: number[];
  recalcular?: boolean;
}

// ============================================
// TIPOS: Configuración de Nómina
// ============================================

export interface ConfiguracionNomina {
  id: number;
  empresa_id: number;
  // Fechas de pago
  dia_pago_mensual: number;
  dia_pago_quincena_1: number;
  dia_pago_quincena_2: number;
  // Seguridad social
  aplica_salud: boolean;
  porcentaje_salud_empleado: number;
  porcentaje_salud_empleador: number;
  aplica_pension: boolean;
  porcentaje_pension_empleado: number;
  porcentaje_pension_empleador: number;
  aplica_fsp: boolean;
  umbral_fsp_smlmv: number;
  // ARL
  aplica_arl: boolean;
  // Parafiscales
  aplica_sena: boolean;
  porcentaje_sena: number;
  aplica_icbf: boolean;
  porcentaje_icbf: number;
  aplica_caja_compensacion: boolean;
  porcentaje_caja: number;
  exento_parafiscales: boolean;
  // Prestaciones
  aplica_cesantias: boolean;
  porcentaje_cesantias: number;
  aplica_intereses_cesantias: boolean;
  porcentaje_intereses_cesantias: number;
  aplica_prima: boolean;
  porcentaje_prima: number;
  aplica_vacaciones: boolean;
  dias_vacaciones_ano: number;
  // Retención
  aplica_retencion_fuente: boolean;
  metodo_retencion: string;
  // Otros
  redondeo_nomina: boolean;
  tipo_redondeo?: string;
  valor_redondeo?: number;
  enviar_desprendible_email: boolean;
  created_at?: string;
  updated_at?: string;
}

export interface ParametrosAnuales {
  id: number;
  vigencia_id: number;
  anio: number;
  smlmv: number;
  auxilio_transporte: number;
  auxilio_conectividad_digital: number;
  subsidio_alimentacion: number;
  uvt: number;
  tope_auxilio_transporte: number;
  tope_maximo_ibc: number;
  tope_minimo_ibc: number;
  umbral_bonificacion_servicios: number;
  tasa_salud_empleado: number;
  tasa_pension_empleado: number;
  tasa_salud_empleador: number;
  tasa_pension_empleador: number;
  tasa_caja_compensacion: number;
  tasa_icbf: number;
  tasa_sena: number;
  tasa_esap: number;
  tasa_ministerio_educacion: number;
  tasa_intereses_cesantias: number;
  porcentaje_bonificacion_bajo: number;
  porcentaje_bonificacion_alto: number;
  vigente: boolean;
}

// ============================================
// TIPOS: Dashboard
// ============================================

export interface DashboardNomina {
  anio: number;
  mes: number;
  parametros_vigentes?: {
    smlmv: number;
    auxilio_transporte: number;
    uvt: number;
  };
  total_empleados: number;
  empleados_activos: number;
  total_nomina_mes: number;
  total_aportes_mes: number;
  periodos_abiertos: number;
  novedades_pendientes: number;
  solicitudes_vacaciones_pendientes: number;
  ultimo_periodo?: {
    codigo: string;
    estado: string;
    total_neto: number;
  };
  comparativo_mes_anterior?: {
    variacion_nomina: number;
    variacion_porcentaje: number;
  };
}

// ============================================
// TIPOS: Concepto de Nómina (migrado desde types.ts)
// ============================================

export interface Concepto {
  id: number;
  codigo: string;
  nombre: string;
  tipo: string; // 'DEVENGO' | 'DEDUCCION'
  categoria: string;
  formula?: string;
  activo: boolean;
  orden: number;
}

// ============================================
// ALIAS: Compatibilidad con tipos legacy (types.ts)
// ============================================

/**
 * DetalleNomina es el nombre legacy para NominaEmpleado.
 * Usado en PeriodoNominaDetalleView y otros componentes antiguos.
 */
export type DetalleNomina = NominaEmpleado;

/**
 * ParametrosAnualesLegacy: versión del tipo ParametrosAnuales que existía en
 * el archivo monolítico types.ts. Tiene campos distintos a la versión canónica
 * (e.g. tasas de seguridad social, topes, bonificaciones). Se preserva para
 * código que dependa de esa estructura hasta completar la migración.
 */
export interface ParametrosAnualesLegacy {
  id: number;
  anio: number;
  smlmv: number;
  auxilio_transporte: number;
  auxilio_conectividad_digital: number;
  subsidio_alimentacion: number;
  uvt: number;
  tope_auxilio_transporte: number;
  tope_maximo_ibc: number;
  tope_minimo_ibc: number;
  umbral_bonificacion_servicios: number;
  tasa_salud_empleado: number;
  tasa_pension_empleado: number;
  tasa_salud_empleador: number;
  tasa_pension_empleador: number;
  tasa_caja_compensacion: number;
  tasa_icbf: number;
  tasa_sena: number;
  tasa_esap: number;
  tasa_ministerio_educacion: number;
  tasa_intereses_cesantias: number;
  porcentaje_bonificacion_bajo: number;
  porcentaje_bonificacion_alto: number;
  estado: 'ABIERTA' | 'CERRADA';
  vigente: boolean;
  descripcion?: string;
  created_at: string;
  updated_at: string;
}

// ============================================
// CONSTANTES: Opciones de Formularios
// ============================================

export const TIPOS_NOMINA = [
  { value: 'mensual', label: 'Mensual' },
  { value: 'quincenal', label: 'Quincenal' },
  { value: 'decadal', label: 'Decadal' },
  { value: 'semanal', label: 'Semanal' },
  { value: 'liquidacion', label: 'Liquidación' },
] as const;

export const ESTADOS_PERIODO = [
  { value: 'borrador', label: 'Borrador' },
  { value: 'calculado', label: 'Calculado' },
  { value: 'aprobado', label: 'Aprobado' },
  { value: 'cerrado', label: 'Cerrado' },
  { value: 'anulado', label: 'Anulado' },
] as const;

export const ESTADOS_NOMINA_EMPLEADO = [
  { value: 'pendiente', label: 'Pendiente' },
  { value: 'calculado', label: 'Calculado' },
  { value: 'aprobado', label: 'Aprobado' },
  { value: 'pagado', label: 'Pagado' },
  { value: 'anulado', label: 'Anulado' },
] as const;

export const MESES = [
  { value: 1, label: 'Enero' },
  { value: 2, label: 'Febrero' },
  { value: 3, label: 'Marzo' },
  { value: 4, label: 'Abril' },
  { value: 5, label: 'Mayo' },
  { value: 6, label: 'Junio' },
  { value: 7, label: 'Julio' },
  { value: 8, label: 'Agosto' },
  { value: 9, label: 'Septiembre' },
  { value: 10, label: 'Octubre' },
  { value: 11, label: 'Noviembre' },
  { value: 12, label: 'Diciembre' },
] as const;
