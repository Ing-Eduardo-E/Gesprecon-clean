import { api } from '@/shared/api/axios'
import type { PaginatedResponse } from '@/types'
import type { PP, CrearPPDto, AnularPPDto, ListarPPsParams } from '../types'

const BASE = '/presupuestal/pagos-presupuestales'

export const ppService = {
  async listar(params: ListarPPsParams): Promise<PaginatedResponse<PP>> {
    const response = await api.get<PaginatedResponse<PP>>(BASE + '/', { params })
    return response.data
  },

  async obtener(id: string): Promise<PP> {
    const response = await api.get<PP>(`${BASE}/${id}/`)
    return response.data
  },

  async crear(dto: CrearPPDto): Promise<PP> {
    const response = await api.post<PP>(BASE + '/', dto)
    return response.data
  },

  async pagar(id: string): Promise<PP> {
    const response = await api.post<PP>(`${BASE}/${id}/pagar/`)
    return response.data
  },

  async anular(id: string, dto: AnularPPDto): Promise<PP> {
    const response = await api.post<PP>(`${BASE}/${id}/anular/`, dto)
    return response.data
  },
}
