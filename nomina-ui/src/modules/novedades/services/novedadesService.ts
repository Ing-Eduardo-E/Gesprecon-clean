import { api } from '@/shared/api/axios'
import type { PaginatedResponse } from '@/types'
import type { Novedad, ListarNovedadesParams } from '../types'

export const novedadesService = {
  async listar(params: ListarNovedadesParams): Promise<PaginatedResponse<Novedad>> {
    const res = await api.get<PaginatedResponse<Novedad>>('/v1/nomina/novedades/', { params })
    return res.data
  },

  async obtener(id: number): Promise<Novedad> {
    const res = await api.get<Novedad>(`/v1/nomina/novedades/${id}/`)
    return res.data
  },

  async crear(data: Partial<Novedad>): Promise<Novedad> {
    const res = await api.post<Novedad>('/v1/nomina/novedades/', data)
    return res.data
  },

  async actualizar(id: number, data: Partial<Novedad>): Promise<Novedad> {
    const res = await api.patch<Novedad>(`/v1/nomina/novedades/${id}/`, data)
    return res.data
  },
}
