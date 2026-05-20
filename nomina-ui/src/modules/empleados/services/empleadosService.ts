import { api } from '@/shared/api/axios'
import type { PaginatedResponse } from '@/types'
import type { Empleado, ListarEmpleadosParams } from '../types'

export const empleadosService = {
  async listar(params: ListarEmpleadosParams): Promise<PaginatedResponse<Empleado>> {
    const res = await api.get<PaginatedResponse<Empleado>>('/v1/nomina/empleados/', { params })
    return res.data
  },

  async obtener(id: number): Promise<Empleado> {
    const res = await api.get<Empleado>(`/v1/nomina/empleados/${id}/`)
    return res.data
  },

  async crear(data: Partial<Empleado>): Promise<Empleado> {
    const res = await api.post<Empleado>('/v1/nomina/empleados/', data)
    return res.data
  },

  async actualizar(id: number, data: Partial<Empleado>): Promise<Empleado> {
    const res = await api.patch<Empleado>(`/v1/nomina/empleados/${id}/`, data)
    return res.data
  },
}
