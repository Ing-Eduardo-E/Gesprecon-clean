import { api } from '@/shared/api/axios'
import type { PaginatedResponse, ListParams } from '@/types'

export type TipoReporteContable =
  | 'LIBRO_DIARIO'
  | 'LIBRO_MAYOR'
  | 'BALANCE_COMPROBACION'
  | 'ESTADO_SITUACION'
  | 'ESTADO_RESULTADOS'
  | 'FLUJO_EFECTIVO'

export type FormatoReporte = 'PDF' | 'XLSX'

export type ReporteContable = {
  id: number
  tipo: TipoReporteContable
  titulo: string
  descripcion: string
  formatos_disponibles: FormatoReporte[]
}

export type SolicitudExportacion = {
  job_id: string
  tipo: TipoReporteContable
  formato: FormatoReporte
  estado: 'PENDING' | 'RUNNING' | 'DONE' | 'ERROR'
  url_descarga: string | null
  created_at: string
}

export type GenerarReporteDto = {
  tipo: TipoReporteContable
  formato: FormatoReporte
  periodo_id?: number
  fecha_desde?: string
  fecha_hasta?: string
}

export const reportesContService = {
  async listar(params: ListParams = {}): Promise<PaginatedResponse<ReporteContable>> {
    const response = await api.get<PaginatedResponse<ReporteContable>>(
      '/v1/contabilidad/reportes/',
      { params },
    )
    return response.data
  },

  async generar(dto: GenerarReporteDto): Promise<SolicitudExportacion> {
    const response = await api.post<SolicitudExportacion>(
      '/v1/contabilidad/reportes/generar/',
      dto,
    )
    return response.data
  },

  async obtenerEstadoJob(jobId: string): Promise<SolicitudExportacion> {
    const response = await api.get<SolicitudExportacion>(
      `/v1/contabilidad/reportes/jobs/${jobId}/`,
    )
    return response.data
  },
}
