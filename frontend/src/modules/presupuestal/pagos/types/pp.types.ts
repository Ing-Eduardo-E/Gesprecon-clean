/**
 * Tipos TypeScript para el módulo PP (Pago Presupuestal)
 * Basado en Decreto 111 de 1996 - Artículos 86-90
 * Conforme a normatividad presupuestal colombiana
 * 
 * FLUJO SIMPLIFICADO: ELABORADO → PAGADO (con fecha_expedicion)
 * ALIGNED WITH BACKEND: EstadoPP and MedioPago enums match Django backend
 */

import type { Beneficiario } from '@/modules/beneficiarios/types/beneficiarios.types'
import type { OP } from '../../obligaciones/types/op.types'

// Estados del PP - flujo simplificado
export const EstadoPP = {
  ELABORADO: 'ELABORADO',      // PP creado, pendiente de pago
  PAGADO: 'PAGADO',            // Pago efectuado (tiene fecha_expedicion)
  ANULADO: 'ANULADO'           // PP cancelado
} as const

export type EstadoPP = typeof EstadoPP[keyof typeof EstadoPP]

// Medios de Pago - aligned with backend/domain/enums/medio_pago.py
export const MedioPago = {
  TRANSFERENCIA: 'TRANSFERENCIA',      // Transferencia bancaria (requiere cuenta)
  CHEQUE: 'CHEQUE',                    // Cheque de gerencia
  CONSIGNACION: 'CONSIGNACION',        // Consignación bancaria (requiere cuenta)
  EFECTIVO: 'EFECTIVO',                // Efectivo (montos menores)
  NOTA_CREDITO: 'NOTA_CREDITO'         // Nota crédito (compensación)
} as const

export type MedioPago = typeof MedioPago[keyof typeof MedioPago]

// Información bancaria del beneficiario
export interface InformacionBancaria {
  banco: string
  tipo_cuenta: 'AHORROS' | 'CORRIENTE'
  numero_cuenta: string
  titular_cuenta: string
}

// Detalle de rubro para reportes
export interface PPDetalleRubro {
  id: number
  rubro_id: number
  codigo_rubro: string
  nombre_rubro: string
  valor: number
}

// Interface principal del PP - aligned with backend DTOs
export interface PP {
  // IDENTIFICACIÓN
  id: number
  numero_pp: string
  vigencia_fiscal: number

  // RELACIÓN CON OP
  op_id: number
  numero_op: string

  // BENEFICIARIO (heredado de OP)
  beneficiario_nombre: string
  beneficiario_documento: string

  // CUENTA BANCARIA (si aplica)
  banco?: string
  tipo_cuenta?: 'AHORROS' | 'CORRIENTE'
  numero_cuenta?: string
  titular_cuenta?: string
  numero_cheque?: string  // Para pagos con cheque

  // VALORES
  valor_pago: number

  // DESCRIPCIÓN
  concepto_pago: string
  observaciones?: string

  // FECHA DE PAGO
  fecha_expedicion?: string  // Fecha en que se realizó el pago

  // TESORERÍA
  medio_pago: MedioPago
  numero_comprobante_pago?: string

  // RESPONSABLES
  elaborado_por: string
  pagado_por_nombre?: string

  // ESTADO
  estado: EstadoPP

  // DETALLE DE RUBROS (para reportes)
  detalles_rubro?: PPDetalleRubro[]

  // INDICADORES DE NEGOCIO
  esta_elaborado: boolean
  esta_pagado: boolean
  puede_confirmarse: boolean  // ELABORADO puede confirmarse
  puede_anularse: boolean     // Solo ELABORADO puede anularse

  // METADATOS
  created_at: string
  updated_at: string
}

// Datos para crear PP - aligned with CrearPPSerializer
export interface CrearPPData {
  op_id: number
  fecha_expedicion?: string  // Opcional al crear, obligatorio al confirmar
  banco?: string
  tipo_cuenta?: 'AHORROS' | 'CORRIENTE'
  numero_cuenta?: string
  titular_cuenta?: string
  numero_cheque?: string  // Para pagos con cheque
  valor_pago: number
  concepto_pago: string
  observaciones?: string
  medio_pago: MedioPago
}

// Datos para editar PP (solo estado ELABORADO)
export interface EditarPPData {
  fecha_expedicion?: string
  valor_pago?: number
  concepto_pago?: string
  observaciones?: string
  medio_pago?: MedioPago
  banco?: string
  tipo_cuenta?: 'AHORROS' | 'CORRIENTE'
  numero_cuenta?: string
  titular_cuenta?: string
  numero_cheque?: string
}

// Datos para confirmar pago - ELABORADO → PAGADO
export interface ConfirmarPagoData {
  fecha_expedicion: string        // Obligatoria al confirmar
  numero_comprobante?: string
  observaciones?: string
  // Contingencia: permite cambiar medio de pago al confirmar
  // (ej: portal bancario caído → emitir cheque)
  medio_pago?: MedioPago
  numero_cheque?: string          // Requerido si medio_pago = CHEQUE
  banco?: string
  tipo_cuenta?: 'AHORROS' | 'CORRIENTE'
  numero_cuenta?: string
  titular_cuenta?: string
}

// Datos para anular PP - aligned with AnularPPSerializer
export interface AnularPPData {
  motivo_anulacion: string
}

// Filtros para listar PPs - aligned with FiltrosListarPPsSerializer
export interface FiltrosListarPPs {
  vigencia_fiscal?: number
  estado?: EstadoPP
  op_id?: number
  beneficiario_documento?: string
  medio_pago?: MedioPago
  fecha_desde?: string
  fecha_hasta?: string
  search?: string
  page?: number
  page_size?: number
}

// Respuesta de operación exitosa
export interface PPResponse {
  success: boolean
  message: string
  data: PP
}

// Respuesta de lista de PPs
export interface PPListResponse {
  count: number
  next: string | null
  previous: string | null
  results: PP[]
}

// Estadísticas de PPs - flujo simplificado
export interface EstadisticasPP {
  empresa_id: number
  vigencia: number
  total_elaborados: number
  total_pagados: number
  total_anulados: number
  total_general: number
  valor_elaborados: number
  valor_pagados: number
  valor_anulados: number
  valor_total: number
  pps_pendientes: number  // Mismo que total_elaborados
}

export const COLORES_ESTADO_PP: Record<EstadoPP, string> = {
  [EstadoPP.ELABORADO]: '#F59E0B',      // Amarillo/Naranja - Pendiente
  [EstadoPP.PAGADO]: '#10B981',         // Verde - Completado
  [EstadoPP.ANULADO]: '#EF4444'         // Rojo - Cancelado
}

export const LABELS_ESTADO_PP: Record<EstadoPP, string> = {
  [EstadoPP.ELABORADO]: 'Elaborado',
  [EstadoPP.PAGADO]: 'Pagado',
  [EstadoPP.ANULADO]: 'Anulado'
}

export const LABELS_MEDIO_PAGO: Record<MedioPago, string> = {
  [MedioPago.TRANSFERENCIA]: 'Transferencia Bancaria',
  [MedioPago.CHEQUE]: 'Cheque',
  [MedioPago.CONSIGNACION]: 'Consignación Bancaria',
  [MedioPago.EFECTIVO]: 'Efectivo',
  [MedioPago.NOTA_CREDITO]: 'Nota Crédito'
}
