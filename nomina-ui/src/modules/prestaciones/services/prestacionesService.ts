import { api } from '@/shared/api/axios'
import type { PaginatedResponse } from '@/types'
import type { Prestacion, ListarPrestacionesParams } from '../types'

export const prestacionesService = {
  async listar(params: ListarPrestacionesParams): Promise<PaginatedResponse<Prestacion>> {
    const res = await api.get<PaginatedResponse<Prestacion>>('/v1/nomina/prestaciones/', { params })
    return res.data
  },

  async obtener(id: number): Promise<Prestacion> {
    const res = await api.get<Prestacion>(`/v1/nomina/prestaciones/${id}/`)
    return res.data
  },
}
