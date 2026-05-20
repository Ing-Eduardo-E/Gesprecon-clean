import type { ObtenerBalanceParams } from '../services/balanceService'

export const balanceQueryKeys = {
  all: ['balance'] as const,
  balance: (filters: ObtenerBalanceParams = {}) =>
    [...balanceQueryKeys.all, 'comprobacion', filters] as const,
}
