import { api } from '@/shared/api/axios'
import type { PaginatedResponse } from '@/types'
import type { RP, CrearRPDto, EditarRPDto, AnularRPDto, ListarRPsParams } from '../types'

const BASE = '/presupuestal/registros-presupuestales'

export const rpService = {
  async listar(params: ListarRPsParams): Promise<PaginatedResponse<RP>> {
    const response = await api.get<PaginatedResponse<RP>>(BASE + '/', { params })
    return response.data
  },

  async obtener(id: string): Promise<RP> {
    const response = await api.get<RP>(`${BASE}/${id}/`)
    return response.data
  },

  async crear(dto: CrearRPDto): Promise<RP> {
    const response = await api.post<RP>(BASE + '/', dto)
    return response.data
  },

  async editar(id: string, dto: EditarRPDto): Promise<RP> {
    const response = await api.patch<RP>(`${BASE}/${id}/`, dto)
    return response.data
  },

  async expedir(id: string): Promise<RP> {
    const response = await api.post<RP>(`${BASE}/${id}/expedir/`)
    return response.data
  },

  async anular(id: string, dto: AnularRPDto): Promise<RP> {
    const response = await api.post<RP>(`${BASE}/${id}/anular/`, dto)
    return response.data
  },
}
