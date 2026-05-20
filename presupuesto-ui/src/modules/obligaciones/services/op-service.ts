import { api } from '@/shared/api/axios'
import type { PaginatedResponse } from '@/types'
import type { OP, CrearOPDto, AnularOPDto, ListarOPsParams } from '../types'

const BASE = '/presupuestal/obligaciones-presupuestales'

export const opService = {
  async listar(params: ListarOPsParams): Promise<PaginatedResponse<OP>> {
    const response = await api.get<PaginatedResponse<OP>>(BASE + '/', { params })
    return response.data
  },

  async obtener(id: string): Promise<OP> {
    const response = await api.get<OP>(`${BASE}/${id}/`)
    return response.data
  },

  async crear(dto: CrearOPDto): Promise<OP> {
    const response = await api.post<OP>(BASE + '/', dto)
    return response.data
  },

  async causar(id: string): Promise<OP> {
    const response = await api.post<OP>(`${BASE}/${id}/causar/`)
    return response.data
  },

  async anular(id: string, dto: AnularOPDto): Promise<OP> {
    const response = await api.post<OP>(`${BASE}/${id}/anular/`, dto)
    return response.data
  },
}
