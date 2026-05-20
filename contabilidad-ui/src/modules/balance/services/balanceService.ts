import { api } from '@/shared/api/axios'
import type { ListParams } from '@/types'

export type FilaBalance = {
  cuenta_id: number
  cuenta_codigo: string
  cuenta_nombre: string
  nivel: number
  saldo_inicial_debito: string
  saldo_inicial_credito: string
  movimiento_debito: string
  movimiento_credito: string
  saldo_final_debito: string
  saldo_final_credito: string
}

export type BalanceComprobacion = {
  vigencia_id: number
  vigencia_anio: number
  periodo_nombre: string
  fecha_corte: string
  filas: FilaBalance[]
  total_debito: string
  total_credito: string
  cuadrado: boolean
}

export type ObtenerBalanceParams = ListParams & {
  periodo_id?: number
  fecha_corte?: string
}

export const balanceService = {
  async obtenerBalance(params: ObtenerBalanceParams = {}): Promise<BalanceComprobacion> {
    const response = await api.get<BalanceComprobacion>(
      '/v1/contabilidad/balance-comprobacion/',
      { params },
    )
    return response.data
  },
}
