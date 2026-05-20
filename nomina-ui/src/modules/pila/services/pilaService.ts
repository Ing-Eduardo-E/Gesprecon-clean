import { api } from '@/shared/api/axios'
import type { PaginatedResponse } from '@/types'
import type { PilaPago, ListarPilaParams } from '../types'

export const pilaService = {
  async listar(params: ListarPilaParams): Promise<PaginatedResponse<PilaPago>> {
    const res = await api.get<PaginatedResponse<PilaPago>>('/v1/nomina/pila/', { params })
    return res.data
  },

  async obtener(id: number): Promise<PilaPago> {
    const res = await api.get<PilaPago>(`/v1/nomina/pila/${id}/`)
    return res.data
  },

  async generar(periodoId: number): Promise<PilaPago> {
    const res = await api.post<PilaPago>('/v1/nomina/pila/generar/', { periodo: periodoId })
    return res.data
  },

  async transmitir(id: number): Promise<PilaPago> {
    const res = await api.post<PilaPago>(`/v1/nomina/pila/${id}/transmitir/`)
    return res.data
  },
}
