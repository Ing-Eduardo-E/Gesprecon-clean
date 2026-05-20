/**
 * Tipos para Ingresos Reconocidos (Documentos REC-YYYY-NNNN)
 * Sincronizados con backend serializers
 */

import type { EstadoReconocimiento } from './enums'

/**
 * Ingreso Reconocido - Derecho adquirido, cartera por cobrar
 */
export interface IngresoReconocido {
  // Identificación
  id: number
  numero_reconocimiento: string // REC-YYYY-NNNN
  vigencia: number

  // Relaciones - Empresa
  empresa: number
  empresa_nombre: string
  empresa_nit: string

  // Relaciones - Rubro
  rubro: number
  rubro_codigo: string
  rubro_nombre: string

  // Tercero deudor
  tercero_tipo_documento: string
  tercero_nit: string
  tercero_nombre: string
  tercero_direccion?: string
  tercero_telefono?: string
  tercero_email?: string

  // Descripción
  concepto: string

  // Valores
  valor_reconocido: string
  valor_recaudado: string
  saldo_por_recaudar: string
  porcentaje_recaudado: string

  // Fechas
  fecha_reconocimiento: string
  fecha_vencimiento?: string

  // Vencimiento
  esta_vencido: boolean
  dias_vencidos?: number

  // Documento soporte
  numero_documento?: string

  // Control
  estado: EstadoReconocimiento
  puede_recaudarse: boolean
  puede_anularse: boolean
  puede_modificarse: boolean
  tiene_modificaciones: boolean
  valor_original: string
  total_modificaciones: string

  // Usuarios
  reconocido_por: number
  reconocido_por_nombre: string
  reconocido_por_email: string
  anulado_por?: number
  anulado_por_nombre?: string

  // Anulación
  fecha_anulacion?: string
  motivo_anulacion?: string

  // Observaciones
  observaciones?: string

  // Auditoría
  created_at: string
  updated_at: string
}

/**
 * Ingreso Reconocido List (vista simplificada)
 */
export interface IngresoReconocidoList {
  id: number
  numero_reconocimiento: string
  vigencia: number
  empresa_nombre: string
  rubro_codigo: string
  rubro_nombre: string
  tercero_nit: string
  tercero_nombre: string
  concepto: string
  valor_reconocido: string
  valor_recaudado: string
  saldo_por_recaudar: string
  porcentaje_recaudado: string
  fecha_reconocimiento: string
  fecha_vencimiento?: string
  esta_vencido: boolean
  dias_vencidos?: number
  estado: EstadoReconocimiento
  reconocido_por_nombre: string
  puede_recaudarse: boolean
  puede_anularse: boolean
  puede_modificarse: boolean
  tiene_modificaciones: boolean
  valor_original?: string
  total_modificaciones?: string
}

/**
 * DTO para reconocer un nuevo ingreso
 */
export interface ReconocerIngresoDTO {
  rubro_id: number
  concepto: string // Mínimo 10 caracteres
  // Nuevo campo: deudor_id (modelo Deudor)
  deudor_id?: number
  // Legacy: tercero_id (modelo Beneficiario - para compatibilidad)
  tercero_id?: number
  // Campos opcionales si no se usa selector (legacy)
  tercero_tipo_documento?: string // Default: 'NIT'
  tercero_nit?: string
  tercero_nombre?: string
  tercero_direccion?: string
  tercero_telefono?: string
  tercero_email?: string
  // Valores
  valor_reconocido: number
  fecha_reconocimiento: string // ISO date
  fecha_vencimiento?: string // ISO date
  numero_documento?: string
  observaciones?: string
}

/**
 * DTO para anular un reconocimiento
 */
export interface AnularReconocimientoDTO {
  motivo_anulacion: string // Mínimo 10 caracteres
  fecha_anulacion: string // ISO date YYYY-MM-DD
}

/**
 * Filtros para consultar reconocimientos
 */
export interface FiltrosReconocimiento {
  vigencia?: number
  estado?: EstadoReconocimiento
  rubro_id?: number
  tercero_nit?: string
  vencidos?: boolean
  fecha_desde?: string
  fecha_hasta?: string
}

/**
 * Aging de cartera - Clasificación por días de vencimiento
 */
export interface CarteraAging {
  total_cartera: string
  total_vencido: string
  menor_30_dias: string
  entre_30_60_dias: string
  entre_60_90_dias: string
  mayor_90_dias: string
  porcentaje_recaudado: string
  cantidad_vencidos: number
  valor_vencido: string
}

/**
 * DTO para consultar cartera
 */
export interface ConsultarCarteraDTO {
  vigencia?: number
  rubro_id?: number
  tercero_nit?: string
  fecha_corte?: string
  solo_vencidos?: boolean
}

/**
 * Response de consulta de cartera con aging
 */
export interface CarteraResponse {
  aging: CarteraAging
  reconocimientos: IngresoReconocidoList[]
  indicadores: {
    total_reconocido: string
    total_recaudado: string
    porcentaje_recaudado: string
    cantidad_total: number
    cantidad_vencidos: number
    valor_vencido: string
    valor_vigente: string
  }
}

/**
 * Tipo de modificación a reconocimiento
 */
export type TipoModificacionReconocimiento = 'ADICION' | 'REDUCCION'

/**
 * DTO para modificar un reconocimiento (adición/reducción)
 */
export interface ModificarReconocimientoDTO {
  tipo: TipoModificacionReconocimiento
  valor_modificacion: number
  fecha_modificacion: string // ISO date YYYY-MM-DD
  justificacion: string // Mínimo 10 caracteres
  documento_soporte?: string
}

/**
 * Registro de modificación de reconocimiento
 */
export interface ModificacionReconocimiento {
  id: number
  numero_modificacion: string // MOD-REC-YYYY-NNNN-N
  fecha_modificacion: string
  tipo: TipoModificacionReconocimiento
  tipo_display: string
  valor_modificacion: string
  valor_anterior: string
  valor_nuevo: string
  justificacion: string
  documento_soporte?: string
  modificado_por: string
  created_at: string
}

/**
 * Response del endpoint de modificar reconocimiento
 */
export interface ModificarReconocimientoResponse {
  message: string
  modificacion: ModificacionReconocimiento
  reconocimiento: IngresoReconocido
}

/**
 * Response del endpoint de historial de modificaciones
 */
export interface HistorialModificacionesResponse {
  reconocimiento_id: number
  numero_reconocimiento: string
  valor_original: string
  valor_actual: string
  total_modificaciones: string
  cantidad_modificaciones: number
  modificaciones: ModificacionReconocimiento[]
}