import { api } from '@/shared/api/axios'
import type { PaginatedResponse, ListParams } from '@/types'

export type TipoPlanilla = 'DISPERSIÓN' | 'COMPROBANTE' | 'COLILLA' | 'CERTIFICADO'

export type Planilla = {
  id: number
  tipo: TipoPlanilla
  nombre: string
  periodo: number
  periodo_nombre: string
  fecha_generacion: string
  url_archivo: string | null
  empresa: number
  created_at: string
}

export type ListarPlanillasParams = ListParams & {
  search?: string
  tipo?: string
  periodo?: number | ''
}

export const planillasService = {
  async listar(params: ListarPlanillasParams): Promise<PaginatedResponse<Planilla>> {
    const res = await api.get<PaginatedResponse<Planilla>>('/v1/nomina/planillas/', { params })
    return res.data
  },

  async obtener(id: number): Promise<Planilla> {
    const res = await api.get<Planilla>(`/v1/nomina/planillas/${id}/`)
    return res.data
  },

  async generar(tipo: TipoPlanilla, periodoId: number): Promise<Planilla> {
    const res = await api.post<Planilla>('/v1/nomina/planillas/generar/', {
      tipo,
      periodo: periodoId,
    })
    return res.data
  },
}
