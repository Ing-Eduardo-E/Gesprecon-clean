import { api } from '@/shared/api/axios'
import type { PaginatedResponse } from '@/types'
import type {
  CDP,
  CrearCDPDto,
  EditarCDPDto,
  AnularCDPDto,
  ListarCDPsParams,
} from '../types'

const BASE = '/presupuestal/disponibilidades'

export const cdpService = {
  async listar(params: ListarCDPsParams): Promise<PaginatedResponse<CDP>> {
    const response = await api.get<PaginatedResponse<CDP>>(BASE + '/', { params })
    return response.data
  },

  async obtener(id: string): Promise<CDP> {
    const response = await api.get<CDP>(`${BASE}/${id}/`)
    return response.data
  },

  async crear(dto: CrearCDPDto): Promise<CDP> {
    const response = await api.post<CDP>(BASE + '/', dto)
    return response.data
  },

  async editar(id: string, dto: EditarCDPDto): Promise<CDP> {
    const response = await api.patch<CDP>(`${BASE}/${id}/`, dto)
    return response.data
  },

  async certificar(id: string): Promise<CDP> {
    const response = await api.post<CDP>(`${BASE}/${id}/certificar/`)
    return response.data
  },

  async anular(id: string, dto: AnularCDPDto): Promise<CDP> {
    const response = await api.post<CDP>(`${BASE}/${id}/anular/`, dto)
    return response.data
  },

  async imprimirPdf(id: string): Promise<Blob> {
    const response = await api.get(`${BASE}/${id}/pdf/`, { responseType: 'blob' })
    return response.data as Blob
  },
}
