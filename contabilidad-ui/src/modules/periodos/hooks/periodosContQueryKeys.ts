import type { ListarPeriodosParams } from '../services/periodosContService'

export const periodosContQueryKeys = {
  all: ['periodos-cont'] as const,
  list: (filters: ListarPeriodosParams = {}) =>
    [...periodosContQueryKeys.all, 'list', filters] as const,
  detail: (id: number) => [...periodosContQueryKeys.all, 'detail', id] as const,
}
