import { api } from '@/shared/api/axios'
import type { PaginatedResponse, ListParams, EstadoAsiento, TipoAsiento } from '@/types'

export type DetalleAsiento = {
  id: number
  asiento_id: number
  cuenta_id: number
  cuenta_codigo: string
  cuenta_nombre: string
  descripcion: string
  debito: string
  credito: string
  naturaleza: 'DEBITO' | 'CREDITO'
  orden: number
}

export type AsientoContable = {
  id: number
  numero: string
  tipo: TipoAsiento
  estado: EstadoAsiento
  fecha: string
  descripcion: string
  periodo_id: number
  periodo_nombre: string
  elaborado_por: number
  elaborado_por_nombre: string
  aprobado_por: number | null
  aprobado_por_nombre: string | null
  total_debito: string
  total_credito: string
  cuadrado: boolean
  detalles: DetalleAsiento[]
  created_at: string
}

export type CrearAsientoDto = {
  tipo: TipoAsiento
  fecha: string
  descripcion: string
  periodo_id: number
  detalles: {
    cuenta_id: number
    descripcion: string
    debito: string
    credito: string
  }[]
}

export type ListarAsientosParams = ListParams & {
  estado?: EstadoAsiento
  tipo?: TipoAsiento
  periodo_id?: number
  fecha_desde?: string
  fecha_hasta?: string
}

export const asientosService = {
  async listarAsientos(
    params: ListarAsientosParams = {},
  ): Promise<PaginatedResponse<AsientoContable>> {
    const response = await api.get<PaginatedResponse<AsientoContable>>(
      '/v1/contabilidad/asientos/',
      { params },
    )
    return response.data
  },

  async obtenerAsiento(id: number): Promise<AsientoContable> {
    const response = await api.get<AsientoContable>(`/v1/contabilidad/asientos/${id}/`)
    return response.data
  },

  async crearAsiento(dto: CrearAsientoDto): Promise<AsientoContable> {
    const response = await api.post<AsientoContable>('/v1/contabilidad/asientos/', dto)
    return response.data
  },

  async aprobarAsiento(id: number): Promise<AsientoContable> {
    const response = await api.post<AsientoContable>(
      `/v1/contabilidad/asientos/${id}/aprobar/`,
    )
    return response.data
  },

  async anularAsiento(id: number, motivo: string): Promise<AsientoContable> {
    const response = await api.post<AsientoContable>(
      `/v1/contabilidad/asientos/${id}/anular/`,
      { motivo },
    )
    return response.data
  },
}
