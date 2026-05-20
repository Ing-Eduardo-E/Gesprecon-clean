/**
 * Tipos para Taxonomías XBRL (R414 + IFE).
 *
 * Modelo de datos alineado con backend:
 *   ReglaMapeoPUC            → regla global (prefijos PUC → fila Excel SSPD)
 *   MapeoPersonalizadoEmpresa → override por empresa
 */

export type CodigoTaxonomia = 'R414' | 'IFE' | 'GRUPO1' | 'GRUPO2' | 'GRUPO3'
export type PeriodoTipo = 'instant' | 'duration'
export type EstadoMapeo = 'mapeado' | 'sin-mapear' | 'sugerido'

export interface ReglaMapeoPUC {
  id: string
  taxonomia: CodigoTaxonomia
  hoja: string
  fila: number
  label: string
  xbrl_concepto: string
  periodo_tipo: PeriodoTipo
  puc_prefijos: string[]
  puc_excluir: string[]
  usar_abs: boolean
  es_ife: boolean
  es_activo: boolean
  orden: number
}

export interface MapeoPersonalizadoEmpresa {
  id: string
  empresa: string
  regla: string
  puc_adicionales: string[]
  puc_excluir_extra: string[]
  activo: boolean
}

export interface MetadataXBRL {
  empresa: string
  nit: string
  vigencia: number
  reglas_aplicadas: number
  cuentas_procesadas: number
}

export interface MetadataIFE extends MetadataXBRL {
  trimestre: number
  nombre_trimestre: string
  fecha_corte: string
}

export interface ResumenReglas {
  total: number
  por_hoja: Record<string, number>
}

/**
 * Parametros para generar ZIP R414
 */
export interface ParamsGenerarR414 {
  vigencia: number
  servicios?: string[]
}

/**
 * Parametros para generar ZIP IFE Trimestral
 */
export interface ParamsGenerarIFE {
  vigencia: number
  trimestre: 1 | 2 | 3 | 4
}
