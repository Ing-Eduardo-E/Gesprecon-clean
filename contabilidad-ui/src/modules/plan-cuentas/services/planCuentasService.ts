import { api } from '@/shared/api/axios'
import type { PaginatedResponse, ListParams } from '@/types'
import type { ClaseCuenta, NaturalezaCuenta } from '@/types'

export type CuentaContable = {
  id: number
  codigo: string
  nombre: string
  nivel: number
  clase: ClaseCuenta
  naturaleza: NaturalezaCuenta
  es_cuenta_final: boolean
  padre_id: number | null
  activa: boolean
  created_at: string
}

export type ListarCuentasParams = ListParams & {
  clase?: ClaseCuenta
  nivel?: number
  es_cuenta_final?: boolean
  activa?: boolean
}

export const planCuentasService = {
  async listarCuentas(params: ListarCuentasParams = {}): Promise<PaginatedResponse<CuentaContable>> {
    const response = await api.get<PaginatedResponse<CuentaContable>>(
      '/v1/contabilidad/plan-cuentas/',
      { params },
    )
    return response.data
  },

  async obtenerCuenta(id: number): Promise<CuentaContable> {
    const response = await api.get<CuentaContable>(`/v1/contabilidad/plan-cuentas/${id}/`)
    return response.data
  },
}
