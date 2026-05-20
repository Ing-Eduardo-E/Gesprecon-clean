/**
 * Tipos para el módulo de días hábiles y festivos en GESPRECON
 */

export type TipoFestivo =
  | 'NACIONAL_FIJO'
  | 'NACIONAL_EMILIANI'
  | 'NACIONAL_PASCUA'
  | 'EMPRESA';

/**
 * Festivo nacional (calculado automáticamente)
 */
export interface FestivoNacional {
  fecha: string;  // ISO format: YYYY-MM-DD
  nombre: string;
  tipo: TipoFestivo;
  es_ley_emiliani: boolean;
}

/**
 * Festivo personalizado de empresa
 */
export interface FestivoEmpresa {
  id: number;
  empresa: number | EmpresaInfo;
  fecha: string;
  nombre: string;
  descripcion?: string;
  es_recurrente: boolean;
  activo: boolean;
  created_at: string;
  updated_at: string;
}

export interface EmpresaInfo {
  id: number;
  nombre: string;
}

/**
 * Datos para crear un festivo de empresa
 */
export interface FestivoEmpresaCreate {
  fecha: string;
  nombre: string;
  descripcion?: string;
  es_recurrente?: boolean;
}

/**
 * Datos para actualizar un festivo de empresa
 */
export interface FestivoEmpresaUpdate extends Partial<FestivoEmpresaCreate> {
  activo?: boolean;
}

/**
 * Información detallada de una fecha
 */
export interface InfoFecha {
  fecha: string;
  dia_semana: string;  // 'Lunes', 'Martes', etc.
  es_fin_de_semana: boolean;
  es_festivo: boolean;
  nombre_festivo: string | null;
  es_dia_habil: boolean;
  fecha_sugerida?: string;  // Solo si no es día hábil
}

/**
 * Response de lista de festivos nacionales
 */
export interface FestivosNacionalesResponse {
  año: number;
  total: number;
  festivos: FestivoNacional[];
}

/**
 * Request para calcular días hábiles
 */
export interface CalcularDiasRequest {
  fecha_inicio: string;
  dias: number;
}

/**
 * Response de cálculo de días hábiles
 */
export interface CalcularDiasResponse {
  fecha_inicio: string;
  dias_habiles: number;
  fecha_resultado: string;
  info_resultado: InfoFecha;
}

/**
 * Request para contar días hábiles entre fechas
 */
export interface ContarDiasRequest {
  fecha_inicio: string;
  fecha_fin: string;
}

/**
 * Response de conteo de días hábiles
 */
export interface ContarDiasResponse {
  fecha_inicio: string;
  fecha_fin: string;
  dias_habiles: number;
  dias_calendario: number;
}

/**
 * Calendario mensual con información de días hábiles
 */
export interface CalendarioMes {
  año: number;
  mes: number;
  total_dias: number;
  dias_habiles: number;
  dias_no_habiles: number;
  calendario: InfoFecha[];
}

/**
 * Resultado de validación de fecha
 */
export interface ResultadoValidacionFecha {
  esValida: boolean;
  fecha: string;
  info: InfoFecha;
  sugerencia: string | null;
}

/**
 * Estado del día en el calendario
 */
export type EstadoDia = 'habil' | 'fin_de_semana' | 'festivo_nacional' | 'festivo_empresa';

/**
 * Información de un día en el calendario (versión simplificada)
 */
export interface InfoDiaCalendario {
  fecha: string;
  dia: number;
  estado: EstadoDia;
  nombre_festivo?: string;
  es_dia_habil: boolean;
}

/**
 * Resumen de festivos para un año
 */
export interface ResumenFestivosAnio {
  año: number;
  festivos_nacionales: number;
  festivos_empresa: number;
  total_dias_habiles: number;
  total_dias_no_habiles: number;
}
