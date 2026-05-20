/**
 * Tipos TypeScript para el módulo de Reservas Presupuestales y Cuentas por Pagar
 * Basado en Art. 89 del Decreto 111 de 1996
 *
 * RESERVA PRESUPUESTAL: RP expedido pero no pagado totalmente al 31/dic
 * CUENTA POR PAGAR: OP causada pero no pagada al 31/dic
 */

export const TipoReserva = {
  RESERVA_PRESUPUESTAL: 'RESERVA',
  CUENTA_POR_PAGAR: 'CUENTA_PAGAR',
} as const

export type TipoReserva = typeof TipoReserva[keyof typeof TipoReserva]

export const LABELS_TIPO_RESERVA: Record<TipoReserva, string> = {
  [TipoReserva.RESERVA_PRESUPUESTAL]: 'Reserva Presupuestal',
  [TipoReserva.CUENTA_POR_PAGAR]: 'Cuenta por Pagar',
}

export const EstadoReserva = {
  CONSTITUIDA: 'CONSTITUIDA',
  EN_EJECUCION: 'EN_EJECUCION',
  EJECUTADA: 'EJECUTADA',
  CANCELADA: 'CANCELADA',
  FENECIDA: 'FENECIDA',
} as const

export type EstadoReserva = typeof EstadoReserva[keyof typeof EstadoReserva]

export const LABELS_ESTADO_RESERVA: Record<EstadoReserva, string> = {
  [EstadoReserva.CONSTITUIDA]: 'Constituida',
  [EstadoReserva.EN_EJECUCION]: 'En Ejecución',
  [EstadoReserva.EJECUTADA]: 'Ejecutada',
  [EstadoReserva.CANCELADA]: 'Cancelada',
  [EstadoReserva.FENECIDA]: 'Fenecida',
}

export const TipoGastoReserva = {
  FUNCIONAMIENTO: 'FUNCIONAMIENTO',
  INVERSION: 'INVERSION',
  SERVICIO_DEUDA: 'SERVICIO_DEUDA',
} as const

export type TipoGastoReserva = typeof TipoGastoReserva[keyof typeof TipoGastoReserva]

export const LABELS_TIPO_GASTO: Record<TipoGastoReserva, string> = {
  [TipoGastoReserva.FUNCIONAMIENTO]: 'Funcionamiento',
  [TipoGastoReserva.INVERSION]: 'Inversión',
  [TipoGastoReserva.SERVICIO_DEUDA]: 'Servicio de la Deuda',
}

export interface DocumentoOrigen {
  tipo: 'RP' | 'OP'
  numero: string
  id: number
}

export interface MovimientoReserva {
  id: number
  tipo_movimiento: 'EJECUCION' | 'CANCELACION' | 'FENECIMIENTO'
  tipo_movimiento_display: string
  valor: number
  observacion: string
  pago_relacionado: number | null
  fecha: string
  usuario: number
  usuario_nombre: string
}

export interface ReservaPresupuestal {
  id: number
  numero_reserva: string
  tipo_reserva: TipoReserva
  tipo_reserva_display: string
  tipo_gasto: TipoGastoReserva
  tipo_gasto_display: string
  estado: EstadoReserva
  estado_display: string

  vigencia_origen_anio: number
  vigencia_ejecucion_anio: number

  rubro_codigo: string
  rubro_nombre: string

  valor_constituido: number
  valor_ejecutado: number
  valor_cancelado: number
  valor_pendiente: number
  porcentaje_ejecucion: number

  fecha_constitucion: string
  fecha_limite_ejecucion: string
  esta_vencida: boolean
  dias_para_vencimiento: number

  documento_origen: DocumentoOrigen | null
  concepto: string
}

export interface ReservaPresupuestalDetalle extends ReservaPresupuestal {
  empresa: number
  vigencia_origen: number
  vigencia_ejecucion: number
  vigencia_origen_info: { id: number; anio: number; estado: string }
  vigencia_ejecucion_info: { id: number; anio: number; estado: string }

  rp_origen: number | null
  op_origen: number | null
  documento_origen_detalle: {
    tipo: 'RP' | 'OP'
    id: number
    numero: string
    objeto?: string
    concepto?: string
    beneficiario?: string
    valor_contrato?: string
    valor_total?: string
    estado: string
  } | null

  rubro: number
  rubro_info: { id: number; codigo: string; nombre: string; tipo_presupuesto: string }

  fecha_ejecucion: string | null
  fecha_cancelacion: string | null
  justificacion_constitucion: string
  observaciones: string | null
  acto_constitucion: number | null

  movimientos: MovimientoReserva[]

  created_at: string
  updated_at: string
  created_by: number
  created_by_nombre: string
  ejecutado_por: number | null
  ejecutado_por_nombre: string | null
  cancelado_por: number | null
  cancelado_por_nombre: string | null
}

export interface ResumenReservas {
  total_reservas: number
  total_cuentas_pagar: number
  valor_reservas: string
  valor_cuentas_pagar: string
  valor_total: string
  constituidas: number
  en_ejecucion: number
  ejecutadas: number
  canceladas: number
  fenecidas: number
  funcionamiento: string
  inversion: string
  servicio_deuda: string
  limite_funcionamiento: string | null
  limite_inversion: string | null
  cumple_limite_funcionamiento: boolean
  cumple_limite_inversion: boolean
}

export interface FiltrosReservas {
  tipo_reserva?: TipoReserva
  estado?: EstadoReserva
  vigencia_origen?: number
  vigencia_ejecucion?: number
  tipo_gasto?: TipoGastoReserva
  vencidas?: boolean
  search?: string
  page?: number
  page_size?: number
}

export interface ReservasListResponse {
  count: number
  next: string | null
  previous: string | null
  results: ReservaPresupuestal[]
}

export interface ConstituirReservasData {
  vigencia_cierre_id: number
  vigencia_nueva_id: number
  acto_administrativo_id?: number | null
  fecha_limite?: string | null
}

export interface ConstituirReservasResponse {
  mensaje: string
  resumen: {
    reservas_creadas: number
    cuentas_pagar_creadas: number
    valor_reservas: string
    valor_cuentas_pagar: string
    valor_total: string
  }
  reservas: ReservaPresupuestal[]
  cuentas_pagar: ReservaPresupuestal[]
  errores: string[]
}

export interface EjecutarReservaData {
  valor: number
  observacion?: string
  pago_id?: number | null
}

export interface CancelarReservaData {
  valor: number
  justificacion: string
}

export interface FenecerVencidasResponse {
  mensaje: string
  fenecidas: number
  valor_liberado: string
  errores: string[]
}

// === Tipos para Límites Art. 78 D.111/96 ===

export interface LimiteReservaDetalle {
  aplica_limite: boolean
  tipo_gasto: TipoGastoReserva
  anio_anterior: number
  apropiacion_anterior: number
  porcentaje_limite: number
  valor_limite: number
  reservas_actuales: number
  disponible: number
  excede_limite: boolean
  porcentaje_utilizado: number
}

export interface LimitesReservasResponse {
  funcionamiento: LimiteReservaDetalle
  inversion: LimiteReservaDetalle
  servicio_deuda: number
  cumple_limites: boolean
}
