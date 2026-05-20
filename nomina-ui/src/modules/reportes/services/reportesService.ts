import { api } from '@/shared/api/axios'
import type { ListParams } from '@/types'

export type TipoReporte =
  | 'NOMINA_PERIODO'
  | 'COLILLAS_PAGO'
  | 'CERTIFICADO_INGRESOS'
  | 'RESUMEN_APORTES'
  | 'LIBRO_NOMINA'
  | 'VACACIONES'
  | 'CESANTIAS'

export type FormatoReporte = 'PDF' | 'XLSX' | 'CSV'

export type ReporteGenerado = {
  id: number
  tipo: TipoReporte
  formato: FormatoReporte
  nombre: string
  url_descarga: string | null
  estado: 'GENERANDO' | 'LISTO' | 'ERROR'
  fecha_generacion: string
  empresa: number
}

export type GenerarReporteParams = {
  tipo: TipoReporte
  formato: FormatoReporte
  periodo_id?: number
  vigencia_fiscal?: number
  fecha_inicio?: string
  fecha_fin?: string
}

export type ListarReportesParams = ListParams & {
  search?: string
  tipo?: string
}

export const reportesService = {
  async listar(params: ListarReportesParams = {}): Promise<ReporteGenerado[]> {
    const res = await api.get<ReporteGenerado[]>('/v1/nomina/reportes/', { params })
    return res.data
  },

  async generar(data: GenerarReporteParams): Promise<ReporteGenerado> {
    const res = await api.post<ReporteGenerado>('/v1/nomina/reportes/generar/', data)
    return res.data
  },
}
