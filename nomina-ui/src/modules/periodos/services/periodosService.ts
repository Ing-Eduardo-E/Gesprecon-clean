import { api } from '@/shared/api/axios'
import type { PaginatedResponse } from '@/types'
import type { PeriodoNomina, ListarPeriodosParams } from '../types'

export const periodosService = {
  async listar(params: ListarPeriodosParams): Promise<PaginatedResponse<PeriodoNomina>> {
    const res = await api.get<PaginatedResponse<PeriodoNomina>>('/v1/nomina/periodos/', { params })
    return res.data
  },

  async obtener(id: number): Promise<PeriodoNomina> {
    const res = await api.get<PeriodoNomina>(`/v1/nomina/periodos/${id}/`)
    return res.data
  },

  async calcular(id: number): Promise<PeriodoNomina> {
    const res = await api.post<PeriodoNomina>(`/v1/nomina/periodos/${id}/calcular/`)
    return res.data
  },

  async aprobar(id: number): Promise<PeriodoNomina> {
    const res = await api.post<PeriodoNomina>(`/v1/nomina/periodos/${id}/aprobar/`)
    return res.data
  },
}
