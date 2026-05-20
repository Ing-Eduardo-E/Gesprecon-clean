export type ImpactoCambio = 'POSITIVO' | 'NEGATIVO' | 'NEUTRO'
export type TipoCambioCGN = 'SIGNIFICATIVO'

export type CambioDetectado = {
  codigo_cuenta: string
  saldo_anterior: string
  saldo_actual: string
  variacion_absoluta: string
  variacion_porcentual: string
  tipo_cambio: TipoCambioCGN
  impacto: ImpactoCambio
}

export type DetectarCambiosResponse = {
  success: boolean
  vigencia: number
  total: number
  cambios: CambioDetectado[]
}

export type SincronizacionResult = {
  success: boolean
  creados: number
  actualizados: number
  eliminados: number
  total_detectados: number
}

export type GenerarCGN2025005Response = {
  success: boolean
  archivo: string
  nombre_archivo: string
  registros_count: number
  errores: string[]
  sincronizacion: SincronizacionResult
  message?: string
}

export type ParamsCambiosRelevantes = {
  vigencia: number
}
