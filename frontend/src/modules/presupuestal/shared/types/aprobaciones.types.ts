/**
 * Tipos para sistema de aprobaciones presupuestales
 * Define las interfaces para el control de bloqueo/desbloqueo de presupuestos
 */

// Importar TipoPresupuesto desde la definición central
import { TipoPresupuesto } from '../../shared/types/presupuestal.types'

// ============================================================================
// CONSTANTES Y TIPOS DE ESTADO
// ============================================================================

/**
 * Estados posibles de una aprobación presupuestal
 * @constant
 */
export const ESTADOS_APROBACION = {
  BORRADOR: 'BORRADOR',
  APROBADO: 'APROBADO'
} as const

/**
 * Tipo de estado de aprobación (derivado de ESTADOS_APROBACION)
 */
export type EstadoAprobacion = (typeof ESTADOS_APROBACION)[keyof typeof ESTADOS_APROBACION]

/**
 * Re-exportar TipoPresupuesto para compatibilidad
 */
export type { TipoPresupuesto }

/**
 * Constante de tipos de presupuesto para uso en el módulo
 * @constant
 */
export const TIPOS_PRESUPUESTO = {
  INGRESO: 'INGRESO' as TipoPresupuesto,
  GASTO: 'GASTO' as TipoPresupuesto
} as const

export interface AprobacionPresupuestal {
  id: number
  empresa_id: number
  tipo_presupuesto: TipoPresupuesto
  vigencia_fiscal: number
  estado: EstadoAprobacion
  fecha_aprobacion?: string
  fecha_creacion: string
  fecha_actualizacion: string
  creado_por?: string
  aprobado_por?: string
  observaciones?: string
}

export interface FormularioAprobacion {
  empresa_id: number
  vigencia: number
  tipo_presupuesto: TipoPresupuesto
  usuario?: string
  observaciones?: string
}

export interface EstadoAprobacionResponse {
  tipo_presupuesto?: TipoPresupuesto // Para compatibilidad
  vigencia_fiscal: number
  aprobado?: boolean // Para compatibilidad
  fecha_aprobacion?: string
  aprobado_por?: string
  observaciones?: string
  // Nuevo formato: estados por tipo
  INGRESO?: {
    aprobado: boolean
    fecha_aprobacion?: string
    aprobado_por?: string
    observaciones?: string
  }
  GASTO?: {
    aprobado: boolean
    fecha_aprobacion?: string
    aprobado_por?: string
    observaciones?: string
  }
}

export interface ValidacionOperacion {
  permitida: boolean
  motivo?: string
  requiere_aprobacion: boolean
  tipo_presupuesto_bloqueado?: TipoPresupuesto
}

// Para dashboard y estadísticas
export interface EstadisticasAprobacion {
  total_aprobaciones: number
  por_tipo: Record<TipoPresupuesto, number>
  por_estado: Record<EstadoAprobacion, number>
  por_vigencia: Record<number, {
    ingresos_aprobado: boolean
    gastos_aprobado: boolean
    fecha_ultima_modificacion: string
  }>
  vigencia_actual: number
}