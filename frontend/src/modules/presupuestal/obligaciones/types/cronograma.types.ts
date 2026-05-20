/**
 * Tipos TypeScript para el sistema de herencia de cronogramas RP → OP
 * 
 * Este módulo define las interfaces y tipos necesarios para gestionar
 * los cronogramas de pago heredados desde un Registro Presupuestal (RP)
 * hacia las Obligaciones Presupuestales (OP).
 */

/**
 * Estados posibles de una cuota en el cronograma de OP
 */
export const EstadoCuotaOP = {
  PENDIENTE: 'PENDIENTE',
  PAGADA: 'PAGADA',
  VENCIDA: 'VENCIDA',
  ANULADA: 'ANULADA',
} as const

export type EstadoCuotaOP = typeof EstadoCuotaOP[keyof typeof EstadoCuotaOP]

/**
 * Representa una cuota del cronograma heredado en una OP
 */
export interface CuotaCronogramaOP {
  id: number
  op: number
  cuota_origen_rp: number
  numero_cuota: number
  numero_cuota_rp: number
  valor_cuota: string
  porcentaje_cuota: string
  descripcion: string
  fecha_pago_programada: string
  fecha_pago_real: string | null
  estado: EstadoCuotaOP
  esta_vencida: boolean
  dias_hasta_pago: number
  config_dias_laborales_snapshot: Record<string, unknown> | null
  created_at: string
  updated_at: string
}

/**
 * Resumen estadístico del cronograma de una OP
 */
export interface ResumenCronogramaOP {
  total_cuotas: number
  cuotas_pendientes: number
  cuotas_pagadas: number
  cuotas_vencidas: number
  cuotas_anuladas: number
  valor_total: string
  valor_pagado: string
  valor_pendiente: string
  valor_vencido: string
  proxima_cuota_fecha: string | null
  proxima_cuota_valor: string | null
  proxima_cuota_numero: number | null
  porcentaje_ejecutado: string
}

/**
 * Request para heredar cronograma desde RP a OP
 */
export interface HeredarCronogramaRequest {
  rp_id: number
  op_id: number
  heredar_fechas?: boolean
  heredar_valores?: boolean
  heredar_descripciones?: boolean
  heredar_configuracion_dias?: boolean
  validar_suma_valores?: boolean
}

/**
 * Cuota individual en la respuesta de herencia
 */
export interface CuotaHeredadaResponse {
  numero_cuota: number
  valor_cuota: string
  porcentaje_cuota: string
  fecha_pago_programada: string
  descripcion: string
  cuota_origen_id: number
}

/**
 * Respuesta del endpoint de heredar cronograma
 */
export interface HeredarCronogramaResponse {
  success: boolean
  message: string
  data: {
    op_id: number
    total_cuotas: number
    valor_total: string
    cuotas: CuotaHeredadaResponse[]
  }
  advertencias: string[]
}

/**
 * Request para marcar una cuota como pagada
 */
export interface MarcarCuotaPagadaRequest {
  fecha_pago?: string
  observaciones?: string
}

/**
 * Request para actualizar el estado de una cuota
 */
export interface ActualizarEstadoCuotaRequest {
  nuevo_estado: EstadoCuotaOP
  motivo?: string
}

/**
 * Respuesta genérica de operación sobre cuota
 */
export interface CuotaOperacionResponse {
  success: boolean
  message: string
  data: CuotaCronogramaOP
}

/**
 * Respuesta de listar cuotas por OP
 */
export interface CuotasPorOPResponse {
  success: boolean
  data: CuotaCronogramaOP[]
  total: number
}

/**
 * Respuesta del resumen de cronograma
 */
export interface ResumenCronogramaResponse {
  success: boolean
  data: ResumenCronogramaOP
}

/**
 * Estadísticas generales de cronogramas
 */
export interface EstadisticasCronogramas {
  total_ops_con_cronograma: number
  total_cuotas: number
  cuotas_por_estado: Record<
    string,
    {
      count: number
      total_valor: string
    }
  >
  valor_total_cronogramas: string
}

/**
 * Respuesta de estadísticas generales
 */
export interface EstadisticasCronogramasResponse {
  success: boolean
  data: EstadisticasCronogramas
}

/**
 * Filtros para listar cuotas
 */
export interface FiltrosCuotasOP {
  op?: number
  estado?: EstadoCuotaOP
  numero_cuota?: number
}

/**
 * Colores para los estados de cuota
 */
export const COLORES_ESTADO_CUOTA: Record<EstadoCuotaOP, string> = {
  [EstadoCuotaOP.PENDIENTE]: '#F59E0B', // Amarillo/Naranja
  [EstadoCuotaOP.PAGADA]: '#10B981', // Verde
  [EstadoCuotaOP.VENCIDA]: '#EF4444', // Rojo
  [EstadoCuotaOP.ANULADA]: '#6B7280', // Gris
}

/**
 * Etiquetas para los estados de cuota
 */
export const ETIQUETAS_ESTADO_CUOTA: Record<EstadoCuotaOP, string> = {
  [EstadoCuotaOP.PENDIENTE]: 'Pendiente',
  [EstadoCuotaOP.PAGADA]: 'Pagada',
  [EstadoCuotaOP.VENCIDA]: 'Vencida',
  [EstadoCuotaOP.ANULADA]: 'Anulada',
}
