/**
 * Tipos para Reintegros de Ingresos (Documentos REI-YYYY-NNNN)
 * Sincronizados con backend serializers
 */

// --- Constantes ---

export const EstadoReintegro = {
  SOLICITADO: 'SOLICITADO',
  APROBADO: 'APROBADO',
  PAGADO: 'PAGADO',
  RECHAZADO: 'RECHAZADO',
  ANULADO: 'ANULADO',
} as const

export type EstadoReintegro = (typeof EstadoReintegro)[keyof typeof EstadoReintegro]

export const EstadoReintegroLabels: Record<EstadoReintegro, string> = {
  [EstadoReintegro.SOLICITADO]: 'Solicitado',
  [EstadoReintegro.APROBADO]: 'Aprobado',
  [EstadoReintegro.PAGADO]: 'Pagado',
  [EstadoReintegro.RECHAZADO]: 'Rechazado',
  [EstadoReintegro.ANULADO]: 'Anulado',
}

export const EstadoReintegroColors: Record<EstadoReintegro, string> = {
  [EstadoReintegro.SOLICITADO]: 'bg-amber-100 text-amber-800',
  [EstadoReintegro.APROBADO]: 'bg-blue-100 text-blue-800',
  [EstadoReintegro.PAGADO]: 'bg-green-100 text-green-800',
  [EstadoReintegro.RECHAZADO]: 'bg-red-100 text-red-800',
  [EstadoReintegro.ANULADO]: 'bg-gray-100 text-gray-800',
}

export const MotivoReintegro = {
  PAGO_DUPLICADO: 'PAGO_DUPLICADO',
  PAGO_EXCESIVO: 'PAGO_EXCESIVO',
  ORDEN_JUDICIAL: 'ORDEN_JUDICIAL',
  ERROR_CLASIFICACION: 'ERROR_CLASIFICACION',
  DEVOLUCION_GARANTIA: 'DEVOLUCION_GARANTIA',
  OTRO: 'OTRO',
} as const

export type MotivoReintegro = (typeof MotivoReintegro)[keyof typeof MotivoReintegro]

export const MotivoReintegroLabels: Record<MotivoReintegro, string> = {
  [MotivoReintegro.PAGO_DUPLICADO]: 'Pago Duplicado',
  [MotivoReintegro.PAGO_EXCESIVO]: 'Pago en Exceso',
  [MotivoReintegro.ORDEN_JUDICIAL]: 'Orden Judicial',
  [MotivoReintegro.ERROR_CLASIFICACION]: 'Error de Clasificación',
  [MotivoReintegro.DEVOLUCION_GARANTIA]: 'Devolución de Garantía',
  [MotivoReintegro.OTRO]: 'Otro Motivo',
}

export const MedioPagoReintegro = {
  TRANSFERENCIA: 'TRANSFERENCIA',
  CHEQUE: 'CHEQUE',
  CONSIGNACION: 'CONSIGNACION',
} as const

export type MedioPagoReintegro = (typeof MedioPagoReintegro)[keyof typeof MedioPagoReintegro]

export const MedioPagoReintegroLabels: Record<MedioPagoReintegro, string> = {
  [MedioPagoReintegro.TRANSFERENCIA]: 'Transferencia',
  [MedioPagoReintegro.CHEQUE]: 'Cheque',
  [MedioPagoReintegro.CONSIGNACION]: 'Consignación',
}

// --- Interfaces ---

export interface ReintegroIngreso {
  id: number
  numero_reintegro: string
  fecha_solicitud: string
  fecha_aprobacion: string | null
  fecha_pago: string | null
  vigencia: number
  vigencia_anio: number
  empresa_nombre: string
  recaudo_numero: string
  ingreso_recaudado: number
  rubro_codigo: string
  rubro_nombre: string
  beneficiario: number
  beneficiario_nit: string
  beneficiario_nombre: string
  valor_reintegro: string
  motivo: MotivoReintegro
  motivo_display: string
  estado: EstadoReintegro
  estado_display: string
  solicitado_por_nombre: string
  aprobado_por_nombre: string | null
  puede_aprobarse: boolean
  puede_pagarse: boolean
  puede_anularse: boolean
  created_at: string
}

export interface ReintegroIngresoDetalle extends ReintegroIngreso {
  rubro_ingreso: number
  beneficiario_direccion: string
  beneficiario_telefono: string
  recaudo_valor: string
  justificacion: string
  numero_acto_aprobacion: string
  medio_pago: MedioPagoReintegro | ''
  medio_pago_display: string | null
  numero_comprobante_pago: string
  observaciones: string
  solicitado_por: number
  aprobado_por: number | null
  updated_at: string
}

// --- DTOs ---

export type FiltrosReintegro = {
  estado?: EstadoReintegro
  motivo?: MotivoReintegro
  vigencia_id?: number
  recaudo_id?: number
  beneficiario_id?: number
  fecha_desde?: string
  fecha_hasta?: string
}

export type CrearReintegroData = {
  ingreso_recaudado_id: number
  beneficiario_id: number
  valor_reintegro: number
  motivo: MotivoReintegro
  justificacion: string
  fecha_solicitud: string
  observaciones?: string
}

export type AprobarReintegroData = {
  numero_acto: string
}

export type PagarReintegroData = {
  medio_pago: MedioPagoReintegro
  numero_comprobante: string
}

export type RechazarReintegroData = {
  observacion?: string
}
