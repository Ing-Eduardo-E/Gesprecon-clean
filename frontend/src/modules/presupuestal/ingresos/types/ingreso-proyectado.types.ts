/**
 * Tipos para Ingresos Proyectados (Presupuesto de Ingresos)
 * Sincronizados con backend serializers
 */

import type { EstadoProyeccion } from './enums'

/**
 * Ingreso Proyectado - Presupuesto inicial de ingresos por rubro
 */
export interface IngresoProyectado {
  // Identificación
  id: number
  vigencia_fiscal: number

  // Relaciones
  empresa: number
  empresa_nombre: string
  empresa_nit: string
  rubro: number
  rubro_codigo: string
  rubro_nombre: string
  rubro_descripcion: string
  rubro_tipo: string

  // Valores presupuestales
  valor_proyectado_inicial: string // Decimal as string from API
  valor_proyectado_actual: string
  valor_reconocido: string
  valor_recaudado: string

  // Saldos calculados
  saldo_por_reconocer: string
  saldo_por_recaudar: string
  total_ajustes: string

  // Porcentajes calculados
  porcentaje_reconocido: string
  porcentaje_recaudado: string
  eficiencia_recaudo: string

  // Control
  estado: EstadoProyeccion
  puede_ajustarse: boolean
  tiene_movimientos: boolean

  // Auditoría
  created_at: string
  updated_at: string
}

/**
 * Ingreso Proyectado List (vista simplificada para tablas)
 */
export interface IngresoProyectadoList {
  id: number
  vigencia_fiscal: number
  empresa_nombre: string
  rubro_codigo: string
  rubro_nombre: string
  valor_proyectado: string // alias de valor_proyectado_actual para compatibilidad
  valor_proyectado_inicial: string
  valor_proyectado_actual: string
  valor_reconocido: string
  valor_recaudado: string
  saldo_por_reconocer: string
  saldo_por_recaudar: string
  porcentaje_reconocido: string
  porcentaje_recaudado: string
  estado: EstadoProyeccion
  estado_display: string
  puede_ajustarse: boolean
}

/**
 * DTO para ajustar proyección (modificación presupuestal)
 */
export interface AjustarProyeccionDTO {
  valor_ajuste: number // Positivo para aumento, negativo para disminución
  justificacion: string // Mínimo 20 caracteres (cambió de 'motivo' a 'justificacion')
  numero_acuerdo?: string // Obligatorio para disminuciones
  fecha_acuerdo?: string // ISO date
}

/**
 * Response con totales consolidados por vigencia
 */
export interface TotalesProyeccionResponse {
  vigencia_fiscal: number
  total_proyectado_inicial: string
  total_proyectado_actual: string
  total_reconocido: string
  total_recaudado: string
  saldo_por_reconocer: string
  saldo_por_recaudar: string
  porcentaje_reconocido: string
  porcentaje_recaudado: string
  eficiencia_recaudo: string
}

/**
 * Filtros para consultar proyecciones
 */
export interface FiltrosProyeccion {
  vigencia_fiscal?: number
  rubro_id?: number
  estado?: EstadoProyeccion
}