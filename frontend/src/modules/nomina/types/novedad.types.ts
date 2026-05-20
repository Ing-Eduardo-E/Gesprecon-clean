/**
 * Tipos para el módulo de Nómina - Novedades
 * Alineados con los modelos de Django y la API REST
 * 
 * Sistema de Nómina para entidades públicas colombianas
 */

// ============================================
// TIPOS: Novedades — Alineados con Novedad.TipoNovedad del backend
// ============================================

export type TipoNovedadType =
  // Horas extras y recargos
  | 'horas_extras_diurnas'
  | 'horas_extras_nocturnas'
  | 'horas_extras_diurnas_festivas'
  | 'horas_extras_nocturnas_festivas'
  | 'recargo_nocturno'
  | 'recargo_nocturno_festivo'
  | 'recargo_dominical_festivo'
  // Bonificaciones
  | 'bonificacion'
  | 'bonificacion_ocasional'
  | 'bonificacion_servicios'
  | 'prima_servicios'
  | 'prima_navidad'
  | 'prima_vacaciones'
  | 'prima_tecnica'
  // Auxilios
  | 'auxilio_alimentacion'
  | 'auxilio_transporte'
  | 'auxilio_educacion'
  | 'auxilio_vivienda'
  | 'auxilio_conectividad'
  | 'auxilio_rodamiento'
  | 'auxilio_comunicaciones'
  // Comisiones y otros devengados
  | 'comision'
  | 'viaticos'
  | 'gastos_representacion'
  // Vacaciones y licencias
  | 'vacaciones'
  | 'vacaciones_compensadas'
  | 'licencia_remunerada'
  // Incapacidades
  | 'incapacidad_enfermedad_general'
  | 'incapacidad_accidente_trabajo'
  | 'incapacidad_enfermedad_laboral'
  | 'incapacidad_maternidad'
  | 'incapacidad_paternidad'
  // Licencias
  | 'licencia_no_remunerada'
  | 'licencia_luto'
  | 'licencia_maternidad'
  | 'licencia_paternidad'
  | 'suspension'
  // Deducciones legales (auto-calculadas)
  | 'deduccion_salud'
  | 'deduccion_pension'
  | 'deduccion_fsp_solidaridad'
  | 'deduccion_fsp_subsistencia'
  | 'retencion_fuente'
  // Libranzas y préstamos
  | 'libranza'
  | 'prestamo_empresa'
  | 'anticipo_nomina'
  // Aportes voluntarios
  | 'aporte_afc'
  | 'aporte_voluntario_pension'
  | 'aporte_cooperativa'
  | 'fondo_empleados'
  // Embargos
  | 'embargo_judicial'
  | 'embargo_alimentos'
  | 'embargo_conyugal'
  // Sindicato y otros descuentos
  | 'sindicato'
  | 'descuento_salud_prepagada'
  | 'descuento_plan_complementario'
  // Otros
  | 'otro_devengado'
  | 'otro_descuento'
  // Retroactivos
  | 'retroactivo_salario'
  | 'retroactivo_auxilio'
  | 'retroactivo_otro';

export type CategoriaNovedad = 'devengado' | 'deduccion' | 'ausencia' | 'otro';

export type ClasificacionOperativa =
  | 'hora_extra' | 'recargo' | 'bonificacion' | 'auxilio' | 'comision'
  | 'vacacion' | 'incapacidad' | 'licencia' | 'deduccion_legal'
  | 'deduccion_voluntaria' | 'embargo' | 'libranza' | 'otro';

export type FrecuenciaNovedad = 'unica' | 'periodica' | 'permanente';

export type EstadoNovedad = 'activa' | 'aplicada' | 'cancelada' | 'pendiente';

// ============================================
// Interfaces: Novedad alineada con serializers del backend
// ============================================

export interface Novedad {
  id: number;
  empresa_id: number;
  empleado_id: number;
  empleado_nombre?: string;
  empleado_codigo?: string;
  periodo_id?: number | null;
  tipo: TipoNovedadType;
  tipo_nombre?: string;
  categoria: CategoriaNovedad;
  categoria_nombre?: string;
  clasificacion_operativa?: ClasificacionOperativa;
  descripcion?: string;
  valor: number;
  cantidad: number;
  porcentaje: number;
  fecha_inicio: string;
  fecha_fin?: string | null;
  frecuencia: FrecuenciaNovedad;
  numero_cuotas: number;
  cuota_actual: number;
  estado: EstadoNovedad;
  afecta_ibc: boolean;
  afecta_provision: boolean;
  // Incapacidades
  diagnostico?: string | null;
  codigo_diagnostico?: string | null;
  entidad_pago?: string | null;
  // Embargos
  numero_proceso?: string | null;
  juzgado?: string | null;
  beneficiario_embargo?: string | null;
  // Libranzas
  entidad_financiera?: string | null;
  numero_obligacion?: string | null;
  // Metadata
  observaciones?: string | null;
  created_at?: string;
  updated_at?: string;
}

export interface NovedadListItem {
  id: number;
  empleado_id: number;
  empleado_nombre: string;
  empleado_codigo: string;
  tipo: string;
  tipo_nombre: string;
  categoria: string;
  categoria_nombre: string;
  clasificacion_operativa?: string;
  frecuencia: string;
  fecha_inicio: string;
  fecha_fin?: string | null;
  cantidad: number;
  valor: number;
  estado: string;
  created_at: string;
}

export interface NovedadFilters {
  periodo?: number;
  empleado?: number;
  tipo?: string;
  estado?: string;
  fecha_inicio?: string;
  fecha_fin?: string;
  page?: number;
  page_size?: number;
}

export interface NovedadCreateData {
  empleado_id: number;
  periodo_id?: number;
  tipo: TipoNovedadType;
  categoria: CategoriaNovedad;
  clasificacion_operativa?: ClasificacionOperativa;
  descripcion?: string;
  valor?: number;
  cantidad?: number;
  porcentaje?: number;
  fecha_inicio: string;
  fecha_fin?: string;
  frecuencia?: FrecuenciaNovedad;
  numero_cuotas?: number;
  afecta_ibc?: boolean;
  afecta_provision?: boolean;
  diagnostico?: string;
  codigo_diagnostico?: string;
  entidad_pago?: string;
  numero_proceso?: string;
  juzgado?: string;
  beneficiario_embargo?: string;
  entidad_financiera?: string;
  numero_obligacion?: string;
  observaciones?: string;
}

// ============================================
// TIPOS: Deducciones Fijas
// ============================================

export type TipoDeduccionFija = 
  | 'aporte_voluntario_pension'
  | 'aporte_afc'
  | 'cooperativa'
  | 'sindicato'
  | 'educacion'
  | 'medicina_prepagada'
  | 'fondo_empleados'
  | 'poliza'
  | 'otro';

export interface DeduccionFija {
  id: number;
  empresa_id: number;
  empleado_id: number;
  empleado_nombre?: string;
  concepto_id?: number;
  concepto_codigo?: string;
  concepto_nombre?: string;
  tipo_deduccion: TipoDeduccionFija;
  descripcion: string;
  es_porcentaje: boolean;
  valor_porcentaje?: number;
  valor_fijo?: number;
  base_calculo?: string;
  tercero_id?: number;
  tercero_nombre?: string;
  fecha_inicio: string;
  fecha_fin?: string;
  activo: boolean;
  prioridad?: number;
  created_at?: string;
  updated_at?: string;
}

export interface DeduccionFijaCreateData {
  empresa_id: number;
  empleado_id: number;
  concepto_id?: number;
  tipo_deduccion: TipoDeduccionFija;
  descripcion: string;
  es_porcentaje: boolean;
  valor_porcentaje?: number;
  valor_fijo?: number;
  base_calculo?: string;
  tercero_id?: number;
  fecha_inicio: string;
  fecha_fin?: string;
  prioridad?: number;
}

// ============================================
// TIPOS: Préstamos
// ============================================

export type EstadoPrestamo = 'pendiente' | 'aprobado' | 'rechazado' | 'activo' | 'pagado' | 'cancelado';

export interface Prestamo {
  id: number;
  empresa_id: number;
  empleado_id: number;
  empleado_nombre?: string;
  concepto_id?: number;
  concepto_codigo?: string;
  tipo_prestamo: string;
  descripcion?: string;
  monto_total: number;
  numero_cuotas: number;
  valor_cuota: number;
  tasa_interes?: number;
  cuotas_pagadas: number;
  cuotas_pendientes: number;
  saldo_pendiente: number;
  porcentaje_pagado: number;
  fecha_solicitud: string;
  fecha_aprobacion?: string;
  fecha_inicio_descuento: string;
  fecha_fin_estimada?: string;
  tercero_id?: number;
  tercero_nombre?: string;
  estado: EstadoPrestamo;
  aprobado_por?: string;
  observaciones?: string;
  created_at?: string;
  updated_at?: string;
}

export interface PrestamoCreateData {
  empresa_id: number;
  empleado_id: number;
  concepto_id?: number;
  tipo_prestamo: string;
  descripcion?: string;
  monto_total: number;
  numero_cuotas: number;
  tasa_interes?: number;
  fecha_solicitud: string;
  fecha_inicio_descuento: string;
  tercero_id?: number;
  observaciones?: string;
}

// ============================================
// TIPOS: Embargos
// ============================================

export type TipoEmbargo = 'alimentos' | 'cooperativa' | 'judicial' | 'fiscal' | 'otro';
export type EstadoEmbargo = 'activo' | 'suspendido' | 'terminado';

export interface Embargo {
  id: number;
  empresa_id: number;
  empleado_id: number;
  empleado_nombre?: string;
  tipo_embargo: TipoEmbargo;
  numero_proceso?: string;
  juzgado?: string;
  demandante?: string;
  es_porcentaje: boolean;
  porcentaje?: number;
  valor_fijo?: number;
  base_calculo: string;
  limite_smlmv?: number;
  fecha_inicio: string;
  fecha_fin?: string;
  monto_total?: number;
  monto_descontado: number;
  saldo_pendiente?: number;
  estado: EstadoEmbargo;
  prioridad: number;
  observaciones?: string;
  created_at?: string;
  updated_at?: string;
}

export interface EmbargoCreateData {
  empresa_id: number;
  empleado_id: number;
  tipo_embargo: TipoEmbargo;
  numero_proceso?: string;
  juzgado?: string;
  demandante?: string;
  es_porcentaje: boolean;
  porcentaje?: number;
  valor_fijo?: number;
  base_calculo: string;
  limite_smlmv?: number;
  fecha_inicio: string;
  fecha_fin?: string;
  monto_total?: number;
  prioridad?: number;
  observaciones?: string;
}

// ============================================
// CONSTANTES: Opciones de Formularios
// ============================================

export const TIPO_NOVEDAD_OPCIONES = [
  { value: 'horas_extras_diurnas', label: 'Horas Extras Diurnas (25%)' },
  { value: 'horas_extras_nocturnas', label: 'Horas Extras Nocturnas (75%)' },
  { value: 'horas_extras_diurnas_festivas', label: 'H.E. Diurnas Dom/Fest (100%)' },
  { value: 'horas_extras_nocturnas_festivas', label: 'H.E. Nocturnas Dom/Fest (150%)' },
  { value: 'recargo_nocturno', label: 'Recargo Nocturno (35%)' },
  { value: 'recargo_nocturno_festivo', label: 'Recargo Nocturno Festivo (110%)' },
  { value: 'recargo_dominical_festivo', label: 'Recargo Dominical/Festivo (75%)' },
  { value: 'bonificacion', label: 'Bonificación' },
  { value: 'bonificacion_ocasional', label: 'Bonificación Ocasional' },
  { value: 'prima_tecnica', label: 'Prima Técnica' },
  { value: 'comision', label: 'Comisión' },
  { value: 'viaticos', label: 'Viáticos' },
  { value: 'gastos_representacion', label: 'Gastos de Representación' },
  { value: 'incapacidad_enfermedad_general', label: 'Incapacidad Enfermedad General' },
  { value: 'incapacidad_accidente_trabajo', label: 'Incapacidad Accidente de Trabajo' },
  { value: 'incapacidad_enfermedad_laboral', label: 'Incapacidad Enfermedad Laboral' },
  { value: 'incapacidad_maternidad', label: 'Licencia de Maternidad' },
  { value: 'incapacidad_paternidad', label: 'Licencia de Paternidad' },
  { value: 'licencia_no_remunerada', label: 'Licencia No Remunerada' },
  { value: 'licencia_luto', label: 'Licencia de Luto' },
  { value: 'licencia_maternidad', label: 'Licencia de Maternidad' },
  { value: 'licencia_paternidad', label: 'Licencia de Paternidad' },
  { value: 'licencia_remunerada', label: 'Licencia Remunerada' },
  { value: 'suspension', label: 'Suspensión' },
  { value: 'libranza', label: 'Libranza' },
  { value: 'prestamo_empresa', label: 'Préstamo de Empresa' },
  { value: 'anticipo_nomina', label: 'Anticipo de Nómina' },
  { value: 'aporte_afc', label: 'Aporte AFC' },
  { value: 'aporte_voluntario_pension', label: 'Aporte Voluntario a Pensión' },
  { value: 'aporte_cooperativa', label: 'Aporte Cooperativa' },
  { value: 'fondo_empleados', label: 'Fondo de Empleados' },
  { value: 'embargo_judicial', label: 'Embargo Judicial' },
  { value: 'embargo_alimentos', label: 'Embargo de Alimentos' },
  { value: 'embargo_conyugal', label: 'Embargo Conyugal' },
  { value: 'sindicato', label: 'Cuota Sindical' },
  { value: 'descuento_salud_prepagada', label: 'Descuento Salud Prepagada' },
  { value: 'descuento_plan_complementario', label: 'Descuento Plan Complementario' },
  { value: 'otro_devengado', label: 'Otro Devengado' },
  { value: 'otro_descuento', label: 'Otro Descuento' },
  { value: 'retroactivo_salario', label: 'Retroactivo de Salario' },
  { value: 'retroactivo_auxilio', label: 'Retroactivo de Auxilio' },
  { value: 'retroactivo_otro', label: 'Retroactivo Otro' },
] as const;

export const TIPOS_HORAS_EXTRAS = [
  { value: 'horas_extras_diurnas', label: 'Hora Extra Diurna (25%)' },
  { value: 'horas_extras_nocturnas', label: 'Hora Extra Nocturna (75%)' },
  { value: 'horas_extras_diurnas_festivas', label: 'Hora Extra Dominical Diurna (100%)' },
  { value: 'horas_extras_nocturnas_festivas', label: 'Hora Extra Dominical Nocturna (150%)' },
  { value: 'recargo_nocturno', label: 'Recargo Nocturno (35%)' },
  { value: 'recargo_dominical_festivo', label: 'Recargo Dominical/Festivo (75%)' },
  { value: 'recargo_nocturno_festivo', label: 'Recargo Nocturno Dom/Fest (110%)' },
] as const;

export const TIPOS_INCAPACIDAD = [
  { value: 'incapacidad_enfermedad_general', label: 'Enfermedad General' },
  { value: 'incapacidad_accidente_trabajo', label: 'Accidente de Trabajo' },
  { value: 'incapacidad_enfermedad_laboral', label: 'Enfermedad Laboral' },
] as const;

export const TIPOS_LICENCIA = [
  { value: 'licencia_maternidad', label: 'Licencia de Maternidad' },
  { value: 'licencia_paternidad', label: 'Licencia de Paternidad' },
  { value: 'licencia_luto', label: 'Licencia por Luto' },
  { value: 'licencia_remunerada', label: 'Licencia Remunerada' },
  { value: 'licencia_no_remunerada', label: 'Licencia No Remunerada' },
] as const;

export const ESTADOS_NOVEDAD = [
  { value: 'activa', label: 'Activa' },
  { value: 'aplicada', label: 'Aplicada' },
  { value: 'cancelada', label: 'Cancelada' },
  { value: 'pendiente', label: 'Pendiente' },
] as const;

export const TIPOS_DEDUCCION_FIJA = [
  { value: 'aporte_voluntario_pension', label: 'Aporte Voluntario Pensión' },
  { value: 'aporte_afc', label: 'Aporte AFC' },
  { value: 'cooperativa', label: 'Cooperativa' },
  { value: 'sindicato', label: 'Sindicato' },
  { value: 'educacion', label: 'Educación' },
  { value: 'medicina_prepagada', label: 'Medicina Prepagada' },
  { value: 'fondo_empleados', label: 'Fondo de Empleados' },
  { value: 'poliza', label: 'Póliza/Seguro' },
  { value: 'otro', label: 'Otro' },
] as const;

export const TIPOS_EMBARGO = [
  { value: 'alimentos', label: 'Embargo de Alimentos' },
  { value: 'cooperativa', label: 'Embargo Cooperativa' },
  { value: 'judicial', label: 'Embargo Judicial' },
  { value: 'fiscal', label: 'Embargo Fiscal' },
  { value: 'otro', label: 'Otro Embargo' },
] as const;

export const ESTADOS_PRESTAMO = [
  { value: 'pendiente', label: 'Pendiente Aprobación' },
  { value: 'aprobado', label: 'Aprobado' },
  { value: 'rechazado', label: 'Rechazado' },
  { value: 'activo', label: 'Activo' },
  { value: 'pagado', label: 'Pagado' },
  { value: 'cancelado', label: 'Cancelado' },
] as const;