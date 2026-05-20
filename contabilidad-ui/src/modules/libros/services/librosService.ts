import { api } from '@/shared/api/axios'
import type { PaginatedResponse, ListParams } from '@/types'

export type MovimientoLibro = {
  id: number
  fecha: string
  numero_asiento: string
  descripcion: string
  debito: string
  credito: string
  saldo: string
  tipo_saldo: 'DEBITO' | 'CREDITO'
}

export type LibroMayorCuenta = {
  cuenta_id: number
  cuenta_codigo: string
  cuenta_nombre: string
  saldo_inicial: string
  total_debito: string
  total_credito: string
  saldo_final: string
  movimientos: MovimientoLibro[]
}

export type ListarLibroParams = ListParams & {
  cuenta_id?: number
  fecha_desde?: string
  fecha_hasta?: string
  vigencia_id?: number
}

export const librosService = {
  async obtenerLibroMayor(
    params: ListarLibroParams = {},
  ): Promise<PaginatedResponse<LibroMayorCuenta>> {
    const response = await api.get<PaginatedResponse<LibroMayorCuenta>>(
      '/v1/contabilidad/libro-mayor/',
      { params },
    )
    return response.data
  },
}
