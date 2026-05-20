import { api } from '@/shared/api/axios'
import type { PaginatedResponse } from '@/types'
import type { Retroactivo, ListarRetroactivosParams } from '../types'

export const retroactivosService = {
  async listar(params: ListarRetroactivosParams): Promise<PaginatedResponse<Retroactivo>> {
    const res = await api.get<PaginatedResponse<Retroactivo>>('/v1/nomina/retroactivos/', { params })
    return res.data
  },

  async obtener(id: number): Promise<Retroactivo> {
    const res = await api.get<Retroactivo>(`/v1/nomina/retroactivos/${id}/`)
    return res.data
  },

  async calcular(id: number): Promise<Retroactivo> {
    const res = await api.post<Retroactivo>(`/v1/nomina/retroactivos/${id}/calcular/`)
    return res.data
  },
}
