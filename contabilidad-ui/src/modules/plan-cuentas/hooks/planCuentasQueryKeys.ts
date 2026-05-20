import type { ListarCuentasParams } from '../services/planCuentasService'

export const planCuentasQueryKeys = {
  all: ['plan-cuentas'] as const,
  list: (filters: ListarCuentasParams = {}) =>
    [...planCuentasQueryKeys.all, 'list', filters] as const,
  detail: (id: number) => [...planCuentasQueryKeys.all, 'detail', id] as const,
}
