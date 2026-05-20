/**
 * Enums para el módulo de Ingresos Presupuestales
 * Sincronizados con backend Django (EstadoProyeccion, EstadoReconocimiento, EstadoRecaudo, MedioPago)
 */

/**
 * Estados de la proyección de ingresos (presupuesto inicial)
 */
export const EstadoProyeccion = {
  PROYECTADO: 'PROYECTADO',
  AJUSTADO: 'AJUSTADO',
  CERRADO: 'CERRADO',
} as const

export type EstadoProyeccion = typeof EstadoProyeccion[keyof typeof EstadoProyeccion]

export const EstadoProyeccionLabels: Record<EstadoProyeccion, string> = {
  [EstadoProyeccion.PROYECTADO]: 'Proyectado',
  [EstadoProyeccion.AJUSTADO]: 'Ajustado',
  [EstadoProyeccion.CERRADO]: 'Cerrado',
}

export const EstadoProyeccionColors: Record<EstadoProyeccion, string> = {
  [EstadoProyeccion.PROYECTADO]: 'bg-blue-100 text-blue-800',
  [EstadoProyeccion.AJUSTADO]: 'bg-yellow-100 text-yellow-800',
  [EstadoProyeccion.CERRADO]: 'bg-gray-100 text-gray-800',
}

/**
 * Estados del reconocimiento de ingresos
 */
export const EstadoReconocimiento = {
  RECONOCIDO: 'RECONOCIDO',
  RECAUDADO_PARCIAL: 'RECAUDADO_PARCIAL',
  RECAUDADO_TOTAL: 'RECAUDADO_TOTAL',
  ANULADO: 'ANULADO',
} as const

export type EstadoReconocimiento = typeof EstadoReconocimiento[keyof typeof EstadoReconocimiento]

export const EstadoReconocimientoLabels: Record<EstadoReconocimiento, string> = {
  [EstadoReconocimiento.RECONOCIDO]: 'Reconocido',
  [EstadoReconocimiento.RECAUDADO_PARCIAL]: 'Recaudado Parcial',
  [EstadoReconocimiento.RECAUDADO_TOTAL]: 'Recaudado Total',
  [EstadoReconocimiento.ANULADO]: 'Anulado',
}

export const EstadoReconocimientoColors: Record<EstadoReconocimiento, string> = {
  [EstadoReconocimiento.RECONOCIDO]: 'bg-blue-100 text-blue-800',
  [EstadoReconocimiento.RECAUDADO_PARCIAL]: 'bg-yellow-100 text-yellow-800',
  [EstadoReconocimiento.RECAUDADO_TOTAL]: 'bg-green-100 text-green-800',
  [EstadoReconocimiento.ANULADO]: 'bg-red-100 text-red-800',
}

/**
 * Estados del recaudo de ingresos
 */
export const EstadoRecaudo = {
  RECAUDADO: 'RECAUDADO',
  CONCILIADO: 'CONCILIADO',
  ANULADO: 'ANULADO',
} as const

export type EstadoRecaudo = typeof EstadoRecaudo[keyof typeof EstadoRecaudo]

export const EstadoRecaudoLabels: Record<EstadoRecaudo, string> = {
  [EstadoRecaudo.RECAUDADO]: 'Recaudado',
  [EstadoRecaudo.CONCILIADO]: 'Conciliado',
  [EstadoRecaudo.ANULADO]: 'Anulado',
}

export const EstadoRecaudoColors: Record<EstadoRecaudo, string> = {
  [EstadoRecaudo.RECAUDADO]: 'bg-blue-100 text-blue-800',
  [EstadoRecaudo.CONCILIADO]: 'bg-green-100 text-green-800',
  [EstadoRecaudo.ANULADO]: 'bg-red-100 text-red-800',
}

/**
 * Medios de pago para recaudos de ingresos
 */
export const MedioPago = {
  EFECTIVO: 'EFECTIVO',
  TRANSFERENCIA: 'TRANSFERENCIA',
  CHEQUE: 'CHEQUE',
  PSE: 'PSE',
  DATAFONO: 'DATAFONO',
  CONSIGNACION: 'CONSIGNACION',
  OTROS: 'OTROS',
} as const

export type MedioPago = typeof MedioPago[keyof typeof MedioPago]

export const MedioPagoLabels: Record<MedioPago, string> = {
  [MedioPago.EFECTIVO]: 'Efectivo',
  [MedioPago.TRANSFERENCIA]: 'Transferencia Bancaria',
  [MedioPago.CHEQUE]: 'Cheque',
  [MedioPago.PSE]: 'PSE (Pago en Línea)',
  [MedioPago.DATAFONO]: 'Datáfono (Tarjeta)',
  [MedioPago.CONSIGNACION]: 'Consignación Bancaria',
  [MedioPago.OTROS]: 'Otros Medios',
}

export const MedioPagoIcons: Record<MedioPago, string> = {
  [MedioPago.EFECTIVO]: '💵',
  [MedioPago.TRANSFERENCIA]: '🏦',
  [MedioPago.CHEQUE]: '📝',
  [MedioPago.PSE]: '💻',
  [MedioPago.DATAFONO]: '💳',
  [MedioPago.CONSIGNACION]: '🏧',
  [MedioPago.OTROS]: '📋',
}

/**
 * Estados del DRXC - Documento de Recaudo por Clasificar
 */
export const EstadoDRXC = {
  PENDIENTE: 'PENDIENTE',
  CLASIFICADO_PARCIAL: 'CLASIFICADO_PARCIAL',
  CLASIFICADO: 'CLASIFICADO',
  ANULADO: 'ANULADO',
} as const

export type EstadoDRXC = typeof EstadoDRXC[keyof typeof EstadoDRXC]

export const EstadoDRXCLabels: Record<EstadoDRXC, string> = {
  [EstadoDRXC.PENDIENTE]: 'Pendiente de Clasificar',
  [EstadoDRXC.CLASIFICADO_PARCIAL]: 'Clasificado Parcialmente',
  [EstadoDRXC.CLASIFICADO]: 'Clasificado Totalmente',
  [EstadoDRXC.ANULADO]: 'Anulado',
}

export const EstadoDRXCColors: Record<EstadoDRXC, string> = {
  [EstadoDRXC.PENDIENTE]: 'bg-amber-100 text-amber-800',
  [EstadoDRXC.CLASIFICADO_PARCIAL]: 'bg-yellow-100 text-yellow-800',
  [EstadoDRXC.CLASIFICADO]: 'bg-green-100 text-green-800',
  [EstadoDRXC.ANULADO]: 'bg-red-100 text-red-800',
}

/**
 * Origen del Recaudo (DRXC)
 */
export const OrigenRecaudo = {
  EXTRACTO_BANCARIO: 'EXTRACTO_BANCARIO',
  CONSIGNACION: 'CONSIGNACION',
  TRANSFERENCIA: 'TRANSFERENCIA',
  PSE: 'PSE',
  EFECTIVO: 'EFECTIVO',
  OTRO: 'OTRO',
} as const

export type OrigenRecaudo = typeof OrigenRecaudo[keyof typeof OrigenRecaudo]

export const OrigenRecaudoLabels: Record<OrigenRecaudo, string> = {
  [OrigenRecaudo.EXTRACTO_BANCARIO]: 'Extracto Bancario',
  [OrigenRecaudo.CONSIGNACION]: 'Consignación Directa',
  [OrigenRecaudo.TRANSFERENCIA]: 'Transferencia Electrónica',
  [OrigenRecaudo.PSE]: 'Pago PSE',
  [OrigenRecaudo.EFECTIVO]: 'Recaudo en Efectivo',
  [OrigenRecaudo.OTRO]: 'Otro',
}