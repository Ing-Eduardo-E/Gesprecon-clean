/**
 * Tipos TypeScript para el módulo de Pagos No Presupuestales
 * (Deducciones / Retenciones y Órdenes de Pago No Presupuestal)
 *
 * Conforme a normatividad tributaria colombiana:
 * - Retención en la Fuente: Art. 383 E.T.
 * - Retención de IVA: Art. 437-2 E.T.
 * - Retención de ICA: según acuerdo municipal
 * - Estampillas: según ordenanza departamental
 */

// ── Tipo de deducción ──────────────────────────────────────────────────

export const TipoDeduccion = {
  RETEFUENTE: 'RETEFUENTE',
  RETEIVA: 'RETEIVA',
  RETEICA: 'RETEICA',
  ESTAMPILLA: 'ESTAMPILLA',
  APORTE_SALUD: 'APORTE_SALUD',
  APORTE_PENSION: 'APORTE_PENSION',
  APORTE_ARL: 'APORTE_ARL',
  FONDO_SOLIDARIDAD: 'FONDO_SOLIDARIDAD',
  EMBARGO: 'EMBARGO',
  LIBRANZA: 'LIBRANZA',
  COOPERATIVA: 'COOPERATIVA',
  SINDICATO: 'SINDICATO',
  OTRO: 'OTRO',
} as const

export type TipoDeduccion = (typeof TipoDeduccion)[keyof typeof TipoDeduccion]

export const LABELS_TIPO_DEDUCCION: Record<TipoDeduccion, string> = {
  RETEFUENTE: 'Retención en la Fuente',
  RETEIVA: 'Retención de IVA',
  RETEICA: 'Retención de ICA',
  ESTAMPILLA: 'Estampilla',
  APORTE_SALUD: 'Aporte Salud',
  APORTE_PENSION: 'Aporte Pensión',
  APORTE_ARL: 'Aporte ARL',
  FONDO_SOLIDARIDAD: 'Fondo de Solidaridad',
  EMBARGO: 'Embargo Judicial',
  LIBRANZA: 'Libranza',
  COOPERATIVA: 'Cooperativa',
  SINDICATO: 'Sindicato',
  OTRO: 'Otra Deducción',
}

// ── Estado de deducción ────────────────────────────────────────────────

export const EstadoDeduccion = {
  CAUSADA: 'CAUSADA',
  ACUMULADA: 'ACUMULADA',
  PAGADA: 'PAGADA',
  ANULADA: 'ANULADA',
} as const

export type EstadoDeduccion = (typeof EstadoDeduccion)[keyof typeof EstadoDeduccion]

export const LABELS_ESTADO_DEDUCCION: Record<EstadoDeduccion, string> = {
  CAUSADA: 'Causada',
  ACUMULADA: 'Acumulada',
  PAGADA: 'Pagada',
  ANULADA: 'Anulada',
}

// ── Estado de orden de pago no presupuestal ────────────────────────────

export const EstadoPagoNoPresupuestal = {
  PENDIENTE: 'PENDIENTE',
  PAGADO: 'PAGADO',
  ANULADO: 'ANULADO',
} as const

export type EstadoPagoNoPresupuestal =
  (typeof EstadoPagoNoPresupuestal)[keyof typeof EstadoPagoNoPresupuestal]

export const LABELS_ESTADO_PAGO_NP: Record<EstadoPagoNoPresupuestal, string> = {
  PENDIENTE: 'Pendiente',
  PAGADO: 'Pagado',
  ANULADO: 'Anulado',
}

// ── Medio de pago ──────────────────────────────────────────────────────

export const MedioPagoNP = {
  TRANSFERENCIA: 'TRANSFERENCIA',
  CHEQUE: 'CHEQUE',
  CONSIGNACION: 'CONSIGNACION',
  EFECTIVO: 'EFECTIVO',
  NOTA_CREDITO: 'NOTA_CREDITO',
} as const

export type MedioPagoNP = (typeof MedioPagoNP)[keyof typeof MedioPagoNP]

export const LABELS_MEDIO_PAGO_NP: Record<MedioPagoNP, string> = {
  TRANSFERENCIA: 'Transferencia Bancaria',
  CHEQUE: 'Cheque',
  CONSIGNACION: 'Consignación Bancaria',
  EFECTIVO: 'Efectivo',
  NOTA_CREDITO: 'Nota Crédito',
}

// ── Interfaces principales ─────────────────────────────────────────────

export type DeduccionPresupuestal = {
  id: number
  vigencia_fiscal: number

  // Origen
  pago_origen_id: number
  pago_origen_numero: string
  pago_origen_tipo: string // 'PP' | 'OP' u otro identificador

  // Clasificación
  tipo_deduccion: TipoDeduccion
  concepto: string

  // Cálculo
  base_gravable: number
  porcentaje: number
  valor: number

  // Beneficiario destino (a quién se le paga la deducción)
  beneficiario_destino_id: number
  beneficiario_destino_nombre: string
  beneficiario_destino_documento: string

  // Estado
  estado: EstadoDeduccion
  orden_pago_id?: number | null

  // Auditoría
  fecha_creacion: string
  fecha_actualizacion: string
  creado_por?: string
}

export type OrdenPagoNoPresupuestal = {
  id: number
  numero_orden: string
  vigencia_fiscal: number
  fecha: string

  // Clasificación
  tipo_deduccion: TipoDeduccion

  // Beneficiario (entidad a la que se gira)
  beneficiario_id: number
  beneficiario_nombre: string
  beneficiario_documento: string

  // Valores
  valor_total: number
  cantidad_deducciones: number

  // Pago
  estado: EstadoPagoNoPresupuestal
  medio_pago?: MedioPagoNP
  numero_comprobante?: string
  fecha_pago?: string

  // Información bancaria
  banco?: string
  tipo_cuenta?: 'AHORROS' | 'CORRIENTE'
  numero_cuenta?: string

  // Detalle
  observaciones?: string
  deducciones: DeduccionResumen[]

  // Auditoría
  fecha_creacion: string
  fecha_actualizacion: string
  creado_por?: string
}

export type DeduccionResumen = {
  id: number
  pago_origen_numero: string
  concepto: string
  base_gravable: number
  porcentaje: number
  valor: number
}

// ── Respuestas paginadas ───────────────────────────────────────────────

export type DeduccionesListResponse = {
  count: number
  next: string | null
  previous: string | null
  results: DeduccionPresupuestal[]
}

export type OrdenesListResponse = {
  count: number
  next: string | null
  previous: string | null
  results: OrdenPagoNoPresupuestal[]
}

// ── Filtros ────────────────────────────────────────────────────────────

export type FiltrosDeducciones = {
  vigencia_fiscal?: number
  tipo_deduccion?: TipoDeduccion
  estado?: EstadoDeduccion
  beneficiario_destino_id?: number
  pago_origen_id?: number
  search?: string
  page?: number
  page_size?: number
}

export type FiltrosOrdenesPago = {
  vigencia_fiscal?: number
  tipo_deduccion?: TipoDeduccion
  estado?: EstadoPagoNoPresupuestal
  beneficiario_id?: number
  fecha_desde?: string
  fecha_hasta?: string
  search?: string
  page?: number
  page_size?: number
}

// ── Datos de creación / acción ─────────────────────────────────────────

export type AcumularDeduccionesData = {
  deduccion_ids: number[]
}

export type AcumularDeduccionesResponse = {
  deducciones_acumuladas: number
  grupos: {
    tipo_deduccion: TipoDeduccion
    beneficiario_destino_id: number
    beneficiario_destino_nombre: string
    valor_total: number
    cantidad: number
  }[]
}

export type CrearOrdenPagoData = {
  deduccion_ids: number[]
  observaciones?: string
}

export type PagarOrdenData = {
  medio_pago: MedioPagoNP
  numero_comprobante: string
  banco?: string
  tipo_cuenta?: 'AHORROS' | 'CORRIENTE'
  numero_cuenta?: string
  observaciones?: string
}

export type AnularOrdenData = {
  motivo: string
}

export type ResumenDeducciones = {
  total_causadas: number
  total_acumuladas: number
  total_pagadas: number
  total_anuladas: number
  por_tipo: {
    tipo_deduccion: TipoDeduccion
    label: string
    total: number
    cantidad: number
  }[]
}
