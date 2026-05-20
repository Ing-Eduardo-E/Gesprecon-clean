/**
 * Tipos para el módulo de Nómina - Empleados
 * Alineados con los modelos de Django y la API REST
 * 
 * Sistema de Nómina para entidades públicas colombianas
 * Decreto 1045/1978, Decreto 330/2018, Decreto 473/2022
 */

// ============================================
// TIPOS: Datos Anidados de Empleado
// ============================================

export interface PersonaACargo {
  id?: number;
  nombre: string;
  tipo_documento: string;
  numero_documento: string;
  parentesco: string;
  fecha_nacimiento: string;
  genero: string;
  es_beneficiario_caja: boolean;
  es_beneficiario_salud: boolean;
}

export interface DatosPersonales {
  lugar_nacimiento?: string;
  nacionalidad?: string;
  estado_civil?: string;
  nivel_educativo?: string;
  profesion?: string;
  libreta_militar?: string;
  rh?: string;
  grupo_sanguineo?: string;
  estatura?: number;
  peso?: number;
  alergias?: string;
  enfermedades?: string;
  discapacidad?: boolean;
  tipo_discapacidad?: string;
  contacto_emergencia_nombre?: string;
  contacto_emergencia_telefono?: string;
  contacto_emergencia_parentesco?: string;
}

export interface InformacionContractual {
  tipo_contrato: string;
  tipo_cotizante: string;
  subtipo_cotizante?: string;
  tipo_trabajador?: string;
  numero_contrato?: string;
  fecha_contrato?: string;
  fecha_vencimiento_contrato?: string;
  objeto_contrato?: string;
  nivel_cargo?: string;
  grado?: string;
  escala_salarial?: string;
  jornada_laboral?: string;
  horas_semanales?: number;
  aplica_horas_extras?: boolean;
  centro_costo?: string;
  proyecto?: string;
}

export interface InformacionSeguridadSocial {
  eps_id?: number;
  eps_nombre?: string;
  fondo_pension_id?: number;
  fondo_pension_nombre?: string;
  fondo_cesantias_id?: number;
  fondo_cesantias_nombre?: string;
  caja_compensacion_id?: number;
  caja_compensacion_nombre?: string;
  arl_id?: number;
  arl_nombre?: string;
  es_pensionado?: boolean;
  tiene_pension_vejez?: boolean;
  tiene_pension_invalidez?: boolean;
  es_beneficiario_subsidio?: boolean;
  tipo_subsidio?: string;
  paga_fsp?: boolean;
  porcentaje_fsp_adicional?: number;
}

export interface InformacionBancaria {
  banco_id?: number;
  banco_nombre?: string;
  tipo_cuenta?: string;
  numero_cuenta?: string;
  cuenta_activa?: boolean;
}

export interface HistoricoSalario {
  id: number;
  salario_anterior: number;
  salario_nuevo: number;
  diferencia: number;
  porcentaje_cambio: number;
  fecha_cambio: string;
  motivo?: string;
  created_at: string;
}

export interface HistoricoCargo {
  id: number;
  cargo_anterior: string;
  cargo_nuevo: string;
  fecha_cambio: string;
  motivo?: string;
  created_at: string;
}

export interface TiempoServicio {
  total_dias: number;
  anios: number;
  meses: number;
  dias: number;
  descripcion: string;
}

// ============================================
// TIPOS: Empleado Principal
// ============================================

export type TipoSalario = 'ordinario' | 'integral';
export type NivelRiesgoARL = '1' | '2' | '3' | '4' | '5';
export type EstadoEmpleadoType = 'activo' | 'retirado' | 'suspendido' | 'licencia';

export interface Empleado {
  id: number;
  empresa_id: number;
  tipo_documento: string;
  numero_documento: string;
  primer_nombre: string;
  segundo_nombre?: string;
  primer_apellido: string;
  segundo_apellido?: string;
  nombre_completo?: string;
  genero?: string;
  fecha_nacimiento?: string;
  email?: string;
  telefono?: string;
  direccion?: string;
  ciudad?: string;
  departamento?: string;
  codigo_postal?: string;
  cargo: string;
  dependencia?: string;
  centro_trabajo?: string;
  salario_basico: number;
  tipo_salario: TipoSalario;
  aplica_auxilio_transporte: boolean;
  nivel_riesgo_arl: NivelRiesgoARL;
  fecha_ingreso: string;
  fecha_retiro?: string;
  tipo_retiro?: string;
  motivo_retiro?: string;
  estado: EstadoEmpleadoType;
  // Datos anidados (detail view)
  tiempo_servicio?: TiempoServicio;
  datos_personales?: DatosPersonales;
  informacion_contractual?: InformacionContractual;
  seguridad_social?: InformacionSeguridadSocial;
  informacion_bancaria?: InformacionBancaria;
  personas_a_cargo?: PersonaACargo[];
  historico_salarios?: HistoricoSalario[];
  historico_cargos?: HistoricoCargo[];
  // Metadata
  created_at?: string;
  updated_at?: string;
}

export interface EmpleadoListItem {
  id: number;
  codigo: string;
  /** Tipo de identificación (API: tipo_identificacion) */
  tipo_identificacion: string;
  /** Número de identificación (API: numero_identificacion) */
  numero_identificacion: string;
  nombre_completo: string;
  primer_nombre?: string;
  primer_apellido?: string;
  cargo: string;
  area?: string;
  centro_costo?: string;
  tipo_asignacion_cc?: string | null;
  dependencia?: string;
  /** Salario base mensual (API: salario_base) */
  salario_base: number;
  fecha_ingreso: string;
  fecha_retiro?: string | null;
  estado: string;
  /** Clase de riesgo ARL (API: clase_riesgo_arl) */
  clase_riesgo_arl: string;
  tipo_contrato?: string;
  tipo_salario?: string;
  eps_nombre?: string;
  fondo_pension_nombre?: string;
  email?: string;
  telefono?: string;
  // Auxilios y subsidios (boolean flags)
  subsidio_transporte?: boolean;
  subsidio_alimentacion?: boolean;
  auxilio_conectividad?: boolean;
  es_salario_integral?: boolean;
  // Alias para compatibilidad con código anterior
  tipo_documento?: string;
  numero_documento?: string;
  salario_basico?: number;
  nivel_riesgo_arl?: string;
}

export interface EmpleadoFilters {
  estado?: string;
  dependencia?: string;
  cargo?: string;
  search?: string;
  page?: number;
  page_size?: number;
  /** Filtro de período: devuelve empleados activos durante [periodo_desde, periodo_hasta] */
  periodo_desde?: string;
  periodo_hasta?: string;
}

// ============================================
// TIPOS: Operaciones de Empleado
// ============================================

export interface EmpleadoCreateData {
  empresa_id: number;
  tipo_documento: string;
  numero_documento: string;
  primer_nombre: string;
  segundo_nombre?: string;
  primer_apellido: string;
  segundo_apellido?: string;
  genero?: string;
  fecha_nacimiento?: string;
  email?: string;
  telefono?: string;
  direccion?: string;
  ciudad?: string;
  departamento?: string;
  cargo: string;
  dependencia?: string;
  centro_trabajo?: string;
  tipo_asignacion_cc?: string | null;
  centro_costo?: string | null;
  salario_basico: number;
  tipo_salario: TipoSalario;
  aplica_auxilio_transporte?: boolean;
  nivel_riesgo_arl: NivelRiesgoARL;
  fecha_ingreso: string;
  // Datos anidados opcionales
  datos_personales?: DatosPersonales;
  informacion_contractual?: InformacionContractual;
  seguridad_social?: Partial<InformacionSeguridadSocial>;
  informacion_bancaria?: Partial<InformacionBancaria>;
  personas_a_cargo?: PersonaACargo[];
}

export interface CambioSalarioData {
  nuevo_salario: number;
  fecha_efectiva: string;
  motivo: string;
}

export interface CambioCargoData {
  nuevo_cargo: string;
  nueva_dependencia?: string;
  fecha_efectiva: string;
  motivo?: string;
}

export interface RetiroEmpleadoData {
  fecha_retiro: string;
  tipo_retiro: string;
  motivo?: string;
}

// ============================================
// TIPOS: Catálogos de Seguridad Social
// ============================================

export interface EPS {
  id: number;
  codigo: string;
  nombre: string;
  nit?: string;
  activo: boolean;
}

export interface FondoPension {
  id: number;
  codigo: string;
  nombre: string;
  nit?: string;
  tipo: 'privado' | 'publico';
  activo: boolean;
}

export interface FondoCesantias {
  id: number;
  codigo: string;
  nombre: string;
  nit?: string;
  activo: boolean;
}

export interface CajaCompensacion {
  id: number;
  codigo: string;
  nombre: string;
  nit?: string;
  porcentaje?: number;
  activo: boolean;
}

export interface ARL {
  id: number;
  codigo: string;
  nombre: string;
  nit?: string;
  activo: boolean;
}

export interface BancoNomina {
  id: number;
  codigo: string;
  nombre: string;
  codigo_ach?: string;
  activo: boolean;
}

// ============================================
// TIPOS: Paginación y Respuestas
// ============================================

export interface PaginationInfo {
  page: number;
  page_size: number;
  total: number;
  total_pages: number;
  has_next: boolean;
  has_prev: boolean;
}

export interface PaginatedResponse<T> {
  results: T[];
  count: number;
  next?: string;
  previous?: string;
}

export type EmpleadoListResponse = PaginatedResponse<EmpleadoListItem>;

// ============================================
// TIPOS: Opciones de Formularios
// ============================================

export interface TipoContrato {
  value: string;
  label: string;
}

export interface CategoriaEmpleado {
  value: string;
  label: string;
}

export interface EstadoEmpleado {
  value: string;
  label: string;
}

// Constantes para opciones de formularios
export const TIPOS_DOCUMENTO = [
  { value: 'CC', label: 'Cédula de Ciudadanía' },
  { value: 'CE', label: 'Cédula de Extranjería' },
  { value: 'PA', label: 'Pasaporte' },
  { value: 'TI', label: 'Tarjeta de Identidad' },
  { value: 'NIT', label: 'NIT' },
] as const;

export const TIPOS_SALARIO = [
  { value: 'ordinario', label: 'Salario Ordinario' },
  { value: 'integral', label: 'Salario Integral' },
] as const;

export const NIVELES_RIESGO_ARL = [
  { value: '1', label: 'Nivel I - 0.522%' },
  { value: '2', label: 'Nivel II - 1.044%' },
  { value: '3', label: 'Nivel III - 2.436%' },
  { value: '4', label: 'Nivel IV - 4.350%' },
  { value: '5', label: 'Nivel V - 6.960%' },
] as const;

export const ESTADOS_EMPLEADO = [
  { value: 'activo', label: 'Activo' },
  { value: 'retirado', label: 'Retirado' },
  { value: 'suspendido', label: 'Suspendido' },
  { value: 'licencia', label: 'En Licencia' },
] as const;

export const TIPOS_RETIRO = [
  { value: 'renuncia', label: 'Renuncia Voluntaria' },
  { value: 'despido_justa_causa', label: 'Despido con Justa Causa' },
  { value: 'despido_sin_justa_causa', label: 'Despido sin Justa Causa' },
  { value: 'pension', label: 'Pensión' },
  { value: 'fallecimiento', label: 'Fallecimiento' },
  { value: 'mutuo_acuerdo', label: 'Mutuo Acuerdo' },
  { value: 'fin_contrato', label: 'Fin de Contrato' },
] as const;

// ============================================
// ALIAS: Compatibilidad con tipos legacy (types.ts)
// ============================================

/** Alias legacy para HistoricoSalario */
export type HistorialSalario = HistoricoSalario;

/** Alias legacy para HistoricoCargo */
export type HistorialCargo = HistoricoCargo;

/**
 * EmpleadosListResponse: versión legacy con campos extra de resumen.
 * La versión canónica EmpleadoListResponse es un simple PaginatedResponse.
 */
export interface EmpleadosListResponse extends PaginatedResponse<EmpleadoListItem> {
  activos: number;
  nomina_total: number;
  costo_total: number;
}

/** Contrato: tipo usado en componentes de detalle de empleado */
export interface Contrato {
  id: number;
  tipo: string;
  numero?: string;
  fecha_inicio: string;
  fecha_fin?: string;
  objeto?: string;
  estado: string;
  created_at?: string;
}

/** Datos de formulario para crear/editar empleado (legacy) */
export interface EmpleadoFormData {
  primer_nombre: string;
  segundo_nombre?: string;
  primer_apellido: string;
  segundo_apellido?: string;
  tipo_identificacion?: string;
  numero_identificacion?: string;
  tipo_documento?: string;
  numero_documento?: string;
  fecha_nacimiento?: string;
  genero?: string;
  estado_civil?: string;
  email?: string;
  telefono?: string;
  celular?: string;
  direccion?: string;
  ciudad?: string;
  fecha_ingreso: string;
  tipo_contrato: string;
  tipo_salario: string;
  cargo: string;
  area?: string;
  salario_base: number;
  subsidio_transporte: boolean;
  subsidio_alimentacion: boolean;
  auxilio_conectividad: boolean;
  banco?: number;
  tipo_cuenta?: string;
  numero_cuenta?: string;
  eps_id?: number;
  fondo_pension_id?: number;
  fondo_cesantias_id?: number;
  arl_id?: number;
  clase_riesgo_arl?: string;
  caja_compensacion_id?: number;
}

/** Datos de formulario para crear periodo de nómina (legacy) */
export interface PeriodoNominaFormData {
  anio: number;
  mes: number;
  tipo_periodo: string;
  fecha_inicio: string;
  fecha_fin: string;
  fecha_pago: string;
}

/** Datos de formulario para crear novedad (legacy) */
export interface NovedadFormData {
  empleado: number;
  tipo: string;
  categoria: string;
  clasificacion_operativa?: string;
  fecha_inicio: string;
  fecha_fin?: string;
  cantidad: number;
  valor: number;
  porcentaje?: number;
  frecuencia?: string;
  observaciones?: string;
}