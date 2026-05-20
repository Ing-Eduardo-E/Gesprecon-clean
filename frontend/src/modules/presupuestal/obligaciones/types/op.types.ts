/**
 * Tipos TypeScript para el módulo OP (Obligación Presupuestal)
 * Basado en Decreto 111 de 1996 - Artículos 81-85
 * Conforme a normatividad presupuestal colombiana
 */

import type { Beneficiario } from '@/modules/beneficiarios/types/beneficiarios.types'
import type { RP } from '../../registros/types/rp.types'

export const EstadoOP = {
  BORRADOR: 'BORRADOR',
  CONSTITUIDA: 'CONSTITUIDA',
  ANULADA: 'ANULADA',
  PAGADA: 'PAGADA'
} as const

export type EstadoOP = typeof EstadoOP[keyof typeof EstadoOP]

export const TipoObligacion = {
  CUMPLIMIENTO_CONTRACTUAL: 'CUMPLIMIENTO_CONTRACTUAL',
  PAGO_ANTICIPO: 'PAGO_ANTICIPO',
  PAGO_PARCIAL: 'PAGO_PARCIAL',
  PAGO_FINAL: 'PAGO_FINAL',
  LIQUIDACION: 'LIQUIDACION'
} as const

export type TipoObligacion = typeof TipoObligacion[keyof typeof TipoObligacion]

export interface DocumentoSoporte {
  id: string
  tipo: 'ACTA_RECIBO' | 'FACTURA' | 'CUENTA_COBRO' | 'INFORME' | 'OTRO'
  numero: string
  fecha: string
  descripcion: string
  valor: number
  archivo_url?: string
}

export interface CalculoRetenciones {
  base_gravable: number
  retencion_fuente: number
  retencion_iva: number
  retencion_ica: number
  otros_descuentos: number
  valor_neto_pagar: number
}

// Interface principal de la OP
export interface OP {
  // DATOS DE IDENTIFICACIÓN
  id: string
  numero_op: string
  fecha_constitucion: string
  vigencia_fiscal: number

  // RELACIÓN CON RP OBLIGATORIA
  rp: RP
  rp_id: string

  // DATOS DE LA OBLIGACIÓN
  concepto_obligacion: string
  tipo_obligacion: TipoObligacion
  valor_bruto: number
  periodo_causacion_inicio: string
  periodo_causacion_fin: string

  // BENEFICIARIO (Heredado del RP)
  beneficiario: Beneficiario
  beneficiario_id: string

  // DOCUMENTOS SOPORTE OBLIGATORIOS
  documentos_soporte: DocumentoSoporte[]

  // CÁLCULO DE RETENCIONES Y DESCUENTOS
  calculo_retenciones: CalculoRetenciones

  // INFORMACIÓN ADICIONAL
  observaciones?: string
  lugar_pago: string

  // CONTROL Y AUDITORÍA
  estado: EstadoOP
  usuario_constituye: string
  usuario_autoriza?: string
  fecha_autorizacion?: string
  motivo_anulacion?: string

  // METADATOS
  empresa_id: string
  created_at: string
  updated_at: string
  created_by: string
  updated_by?: string
}

// Datos para crear OP
export interface CrearOPData {
  rp_id: string
  concepto_obligacion: string
  tipo_obligacion: TipoObligacion
  valor_bruto: number
  periodo_causacion_inicio: string
  periodo_causacion_fin: string
  documentos_soporte: Omit<DocumentoSoporte, 'id'>[]
  observaciones?: string
  lugar_pago: string
}

export const COLORES_ESTADO_OP: Record<EstadoOP, string> = {
  [EstadoOP.BORRADOR]: '#6B7280',     // Gris
  [EstadoOP.CONSTITUIDA]: '#C5504B',  // Rojo - Color identificativo OP
  [EstadoOP.PAGADA]: '#10B981',       // Verde
  [EstadoOP.ANULADA]: '#EF4444'       // Rojo oscuro
}

// ==================== DTOs para API Backend ====================

/**
 * DTO para crear nueva Obligación Presupuestal
 * Alineado con backend/apps/presupuestal/application/dtos/op_dto.py
 */
export interface CrearOPDTO {
  // Relación con RP
  rp_id: number

  // Relación con cuota del cronograma (opcional)
  cuota_cronograma_id?: number

  // Documento soporte
  documento_tipo: string  // 'FACTURA', 'CUENTA_COBRO', 'ACTA_RECEPCION', etc.
  documento_numero: string
  documento_fecha: string  // formato ISO: YYYY-MM-DD
  documento_valor: number
  documento_concepto: string
  documento_archivo?: string | File  // Ruta del archivo o File object

  // Descripción de la obligación
  objeto_obligacion: string

  // Beneficiario
  beneficiario: string
  beneficiario_nit: string

  // Valor
  valor_total: number

  // Observaciones opcionales
  observaciones?: string
}

/**
 * DTO para causar Obligación Presupuestal (ELABORADA → CAUSADA)
 */
export interface CausarOPDTO {
  op_id: number
  fecha_causacion: string  // formato ISO: YYYY-MM-DD
  observaciones?: string
}

/**
 * DTO para anular Obligación Presupuestal
 */
export interface AnularOPDTO {
  op_id: number
  motivo_anulacion: string  // Mínimo 10 caracteres
  fecha_anulacion?: string
}

/**
 * DTO para editar Obligación Presupuestal (solo estado ELABORADA)
 * Simplificado: sin campos de documento (se verifican en Contratación)
 */
export interface EditarOPDTO {
  op_id: number

  // Campos editables (todos opcionales)
  objeto_obligacion?: string
  observaciones?: string
  valor_total?: number
}

/**
 * Cuota disponible del cronograma de pagos de un RP
 * Para vinculación con Obligaciones Presupuestales
 */
export interface CuotaDisponible {
  id: number
  numero_cuota: number
  descripcion: string
  valor_cuota: number
  porcentaje_cuota: number
  fecha_pago_programada: string
  fecha_sugerida: string
  estado: string
  esta_vencida: boolean
  dias_vencimiento: number
}

/**
 * Respuesta del endpoint de cuotas disponibles
 */
export interface CuotasDisponiblesResponse {
  success: boolean
  count: number
  cuotas_disponibles: CuotaDisponible[]
  rp_numero: string
  rp_valor: number
}

/**
 * Interfaz completa de Obligación Presupuestal desde el backend
 * Representa la respuesta completa de la API
 */
export interface ObligacionPresupuestal {
  // Identificación
  id: number
  numero_op: string
  vigencia_fiscal: number

  // RP relacionado
  rp_id: number
  numero_rp: string

  // Documento soporte
  documento_tipo: string
  documento_numero: string
  documento_fecha: string
  documento_valor: number
  documento_concepto: string
  documento_archivo?: string

  // Descripción
  objeto_obligacion: string
  observaciones?: string

  // Beneficiario
  beneficiario_nombre: string
  beneficiario_nit: string

  // Valor
  valor_total: number

  // Fechas
  fecha_elaboracion: string
  fecha_causacion?: string
  fecha_anulacion?: string
  fecha_pago?: string
  motivo_anulacion?: string

  // Estado
  estado: string  // 'ELABORADA', 'CAUSADA', 'PAGADA', 'ANULADA'

  // Responsables
  elaborado_por: string
  causado_por?: string

  // Indicadores
  puede_causarse?: boolean
  puede_anularse?: boolean
  puede_editarse?: boolean
  esta_activa?: boolean

  // Auditoría
  created_at: string
  updated_at: string
  created_by: string
  updated_by?: string
}

/**
 * Filtros para listar OPs
 */
export interface FiltrosOP {
  vigencia?: number
  estado?: string
  beneficiario?: string
  rp_id?: number
  fecha_inicio?: string
  fecha_fin?: string
  search?: string
  ordering?: string
  page?: number
  page_size?: number
}

/**
 * Respuesta de la API al listar OPs
 */
export interface OPListResponse {
  count: number
  next?: string
  previous?: string
  results: ObligacionPresupuestal[]
}

/**
 * Respuesta individual de OP
 */
export interface OPResponse {
  success: boolean
  data: ObligacionPresupuestal
  message?: string
}

/**
 * Resumen estadístico de OPs
 */
export interface ResumenOP {
  total_elaboradas: number
  total_causadas: number
  total_pagadas: number
  total_anuladas: number
  total_general: number

  valor_elaboradas: number
  valor_causadas: number
  valor_pagadas: number
  valor_anuladas: number
  valor_total: number

  valor_promedio: number

  ops_pendientes_causacion: number
  ops_valor_alto: number
}
