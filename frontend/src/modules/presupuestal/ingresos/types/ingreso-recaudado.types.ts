/**
 * Tipos para Ingresos Recaudados (Documentos RCA-YYYY-NNNN)
 * Sincronizados con backend serializers
 */

import type { EstadoRecaudo, MedioPago } from './enums'

/**
 * Ingreso Recaudado - Efectivo recibido en caja/banco
 */
export interface IngresoRecaudado {
  // Identificación
  id: number
  numero_recaudo: string // RCA-YYYY-NNNN

  // Relaciones - Empresa
  empresa: number
  empresa_nombre: string
  empresa_nit: string

  // Relaciones - Reconocimiento
  reconocimiento: number
  reconocimiento_numero: string
  reconocimiento_vigencia: number
  reconocimiento_tercero_nit: string
  reconocimiento_tercero_nombre: string
  reconocimiento_concepto: string
  reconocimiento_valor_total: string
  reconocimiento_saldo_pendiente: string

  // Relaciones - Rubro
  rubro_id: number
  rubro_codigo: string
  rubro_nombre: string

  // Datos del recaudo
  valor_recaudado: string
  medio_pago: MedioPago
  recibo_caja: string
  numero_transaccion?: string
  banco?: string
  fecha_recaudo: string
  fecha_consignacion?: string
  observaciones?: string

  // Control
  estado: EstadoRecaudo
  puede_conciliarse: boolean
  puede_anularse: boolean
  dias_sin_conciliar?: number
  esta_conciliado: boolean

  // Usuarios
  recaudado_por: number
  recaudado_por_nombre: string
  recaudado_por_email: string
  conciliado_por?: number
  conciliado_por_nombre?: string
  anulado_por?: number
  anulado_por_nombre?: string

  // Conciliación
  fecha_conciliacion?: string

  // Anulación
  fecha_anulacion?: string
  motivo_anulacion?: string

  // Auditoría
  created_at: string
  updated_at: string
}

/**
 * Ingreso Recaudado List (vista simplificada)
 */
export interface IngresoRecaudadoList {
  id: number
  numero_recaudo: string
  empresa_nombre: string
  reconocimiento: number
  reconocimiento_numero: string
  tercero_nit: string
  tercero_nombre: string
  rubro_codigo: string
  rubro_nombre: string
  valor_recaudado: string
  medio_pago: MedioPago
  medio_pago_display: string
  recibo_caja?: string
  numero_transaccion?: string
  banco?: string
  fecha_recaudo: string
  estado: EstadoRecaudo
  estado_display: string
  recaudado_por_nombre: string
  puede_conciliarse: boolean
  puede_anularse: boolean
  dias_sin_conciliar?: number
}

/**
 * DTO para registrar un nuevo recaudo
 * Simplificado: solo se requiere reconocimiento_id, los demás datos se derivan del reconocimiento
 */
export interface RegistrarRecaudoDTO {
  reconocimiento_id: number
  valor_recaudado: number
  medio_pago: MedioPago
  fecha_recaudo: string // ISO date YYYY-MM-DD
  numero_transaccion?: string
  banco?: string
  numero_cuenta?: string
  observaciones?: string
}

/**
 * DTO para anular un recaudo
 */
export interface AnularRecaudoDTO {
  motivo_anulacion: string // Mínimo 10 caracteres
  fecha_anulacion: string // ISO date YYYY-MM-DD
}

/**
 * DTO para conciliar un recaudo con extracto bancario
 */
export interface ConciliarRecaudoDTO {
  fecha_conciliacion: string // ISO date
  numero_documento_contable?: string
  numero_transaccion?: string
  observaciones_conciliacion?: string
}

/**
 * Filtros para consultar recaudos
 */
export interface FiltrosRecaudo {
  estado?: EstadoRecaudo
  reconocimiento_id?: number
  medio_pago?: MedioPago
  sin_conciliar?: boolean
  fecha_desde?: string
  fecha_hasta?: string
}

/**
 * Estadísticas de recaudos por medio de pago
 */
export interface EstadisticasRecaudoPorMedio {
  medio_pago: MedioPago
  cantidad: number
  valor_total: string
  porcentaje: string
}