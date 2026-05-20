/**
 * Tipos para reportes de Contraloría
 * Sistema independiente para generar reportes oficiales
 */

export const TipoReporte = {
  MODIFICACIONES_INGRESOS: 'modificaciones_ingresos',
  MODIFICACIONES_GASTOS: 'modificaciones_gastos',
  EJECUCION_INGRESOS: 'ejecucion_ingresos',
  EJECUCION_GASTOS: 'ejecucion_gastos'
} as const

export type TipoReporte = typeof TipoReporte[keyof typeof TipoReporte]

export const FormatoExportacion = {
  EXCEL_CONTRALORIA: 'excel_contraloria',
  PDF_OFICIAL: 'pdf_oficial'
} as const

export type FormatoExportacion = typeof FormatoExportacion[keyof typeof FormatoExportacion]

export const Periodicidad = {
  MENSUAL: 'MENSUAL',
  TRIMESTRAL: 'TRIMESTRAL',
  SEMESTRAL: 'SEMESTRAL',
  ANUAL: 'ANUAL'
} as const

export type Periodicidad = typeof Periodicidad[keyof typeof Periodicidad]

export interface ParametrosReporte {
  mes_hasta?: number
  incluir_detalle?: boolean
  incluir_acumulado?: boolean
  filtrar_por_tipo?: string[]
}

export interface SolicitudReporte {
  tipo_reporte: TipoReporte
  vigencia_fiscal: number
  formato_exportacion?: FormatoExportacion
  parametros?: ParametrosReporte
}

export interface ConfiguracionReporte {
  id: number
  tipo_reporte: TipoReporte
  nombre_reporte: string
  organismo_destino: string
  periodicidad: Periodicidad
  version: string
  activo: boolean
  configuracion_columnas: Record<string, unknown>
  configuracion_filtros: Record<string, unknown>
}

export interface HistorialReporte {
  id: number
  configuracion_reporte: ConfiguracionReporte
  vigencia_fiscal: number
  fecha_generacion: string
  usuario_generador: string
  parametros_utilizados: Record<string, unknown>
  archivo_generado?: string
  estado: 'GENERANDO' | 'COMPLETADO' | 'ERROR'
  mensaje_error?: string
}

export interface TipoReporteDisponible {
  codigo: TipoReporte
  nombre: string
  descripcion: string
  parametros_requeridos: string[]
  parametros_opcionales: string[]
}

export interface FormatoDisponible {
  codigo: FormatoExportacion
  nombre: string
  extension: string
  descripcion: string
}

// Formulario para generar reportes
export interface FormularioGenerarReporte {
  tipo_reporte: TipoReporte
  vigencia_fiscal: number
  formato_exportacion: FormatoExportacion
  mes_hasta?: number
  incluir_detalle?: boolean
  incluir_acumulado?: boolean
  filtrar_por_tipo?: string[]
}