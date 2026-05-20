import { api } from '@/shared/api/axios'
import type { PaginatedResponse, ListParams } from '@/types'

export type TipoRubroNomina = 'DEVENGO' | 'DEDUCCION' | 'APORTE_PATRONAL' | 'PROVISION'

export type RubroNomina = {
  id: number
  codigo: string
  nombre: string
  tipo: TipoRubroNomina
  activo: boolean
  aplica_retencion: boolean
  aplica_parafiscales: boolean
  orden: number
  empresa: number
}

export type ListarRubrosNominaParams = ListParams & {
  search?: string
  tipo?: string
  activo?: boolean
}

export const rubrosNominaService = {
  async listar(params: ListarRubrosNominaParams): Promise<PaginatedResponse<RubroNomina>> {
    const res = await api.get<PaginatedResponse<RubroNomina>>('/v1/nomina/rubros/', { params })
    return res.data
  },

  async obtener(id: number): Promise<RubroNomina> {
    const res = await api.get<RubroNomina>(`/v1/nomina/rubros/${id}/`)
    return res.data
  },
}
