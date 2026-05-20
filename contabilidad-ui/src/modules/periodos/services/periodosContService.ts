import { api } from '@/shared/api/axios'
import type { PaginatedResponse, ListParams, EstadoPeriodo } from '@/types'

export type PeriodoContable = {
  id: number
  anio: number
  mes: number
  nombre: string
  estado: EstadoPeriodo
  fecha_inicio: string
  fecha_fin: string
  fecha_cierre: string | null
  cerrado_por: number | null
  created_at: string
}

export type ListarPeriodosParams = ListParams & {
  anio?: number
  estado?: EstadoPeriodo
}

export const periodosContService = {
  async listarPeriodos(
    params: ListarPeriodosParams = {},
  ): Promise<PaginatedResponse<PeriodoContable>> {
    const response = await api.get<PaginatedResponse<PeriodoContable>>(
      '/v1/contabilidad/periodos/',
      { params },
    )
    return response.data
  },

  async obtenerPeriodo(id: number): Promise<PeriodoContable> {
    const response = await api.get<PeriodoContable>(`/v1/contabilidad/periodos/${id}/`)
    return response.data
  },

  async cerrarPeriodo(id: number): Promise<PeriodoContable> {
    const response = await api.post<PeriodoContable>(`/v1/contabilidad/periodos/${id}/cerrar/`)
    return response.data
  },

  async abrirPeriodo(id: number): Promise<PeriodoContable> {
    const response = await api.post<PeriodoContable>(`/v1/contabilidad/periodos/${id}/abrir/`)
    return response.data
  },
}
