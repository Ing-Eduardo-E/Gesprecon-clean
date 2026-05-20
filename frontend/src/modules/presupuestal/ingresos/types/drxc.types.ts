/**
 * Tipos para DRXC - Documento de Recaudo por Clasificar (DRXC-YYYY-NNNN)
 * Sincronizados con backend serializers
 */

import type { EstadoDRXC, OrigenRecaudo } from './enums'

/**
 * Clasificación de un DRXC (tabla puente DRXC → Rubro/Reconocido/Recaudado)
 */
export interface ClasificacionDRXC {
  id: number
  drxc: number
  rubro_ingreso: number
  rubro_codigo: string
  rubro_nombre: string
  ingreso_reconocido: number | null
  reconocimiento_numero: string | null
  ingreso_recaudado: number | null
  recaudo_numero: string | null
  valor: string
  observaciones: string
  clasificado_por: number
  clasificado_por_nombre: string
  fecha_clasificacion: string
}

/**
 * DRXC - Vista de lista
 */
export interface DRXCList {
  id: number
  numero_drxc: string
  fecha_recaudo: string
  fecha_registro: string
  vigencia: number
  vigencia_anio: number
  empresa_nombre: string
  valor_total: string
  valor_clasificado: string
  valor_pendiente: string
  estado: EstadoDRXC
  estado_display: string
  origen_recaudo: OrigenRecaudo
  origen_recaudo_display: string
  referencia_bancaria: string
  cuenta_bancaria: string
  entidad_bancaria: string
  tercero_nombre: string
  tercero_identificacion: string
  concepto: string
  registrado_por_nombre: string
  total_clasificaciones: number
  puede_clasificarse: boolean
  puede_anularse: boolean
  created_at: string
}

/**
 * DRXC - Vista de detalle (con clasificaciones nested)
 */
export interface DRXCDetail extends DRXCList {
  observaciones: string
  registrado_por: number
  clasificaciones: ClasificacionDRXC[]
  updated_at: string
}

/**
 * DTO para crear un nuevo DRXC
 */
export type CrearDRXCData = {
  fecha_recaudo: string
  valor_total: number | string
  origen_recaudo: OrigenRecaudo
  referencia_bancaria?: string
  cuenta_bancaria?: string
  entidad_bancaria?: string
  tercero_nombre?: string
  tercero_identificacion?: string
  concepto?: string
  observaciones?: string
}

/**
 * DTO para clasificar un DRXC
 */
export type ClasificarDRXCData = {
  rubro_ingreso_id: number
  ingreso_reconocido_id?: number | null
  valor: number | string
  observaciones?: string
}

/**
 * DTO para anular un DRXC
 */
export type AnularDRXCData = {
  motivo?: string
}

/**
 * Filtros para listar DRXC
 */
export type FiltrosDRXC = {
  estado?: EstadoDRXC
  origen_recaudo?: OrigenRecaudo
  fecha_desde?: string
  fecha_hasta?: string
  search?: string
}

/**
 * Resumen estadístico de DRXC
 */
export type ResumenDRXC = {
  total_documentos: number
  por_estado: {
    pendientes: number
    clasificados_parcial: number
    clasificados: number
    anulados: number
  }
  montos: {
    total_valor: string
    total_clasificado: string
    total_pendiente: string
  }
}
