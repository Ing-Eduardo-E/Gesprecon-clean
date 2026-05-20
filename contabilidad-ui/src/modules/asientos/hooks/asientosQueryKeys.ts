import type { ListarAsientosParams } from '../services/asientosService'

export const asientosQueryKeys = {
  all: ['asientos'] as const,
  list: (filters: ListarAsientosParams = {}) =>
    [...asientosQueryKeys.all, 'list', filters] as const,
  detail: (id: number) => [...asientosQueryKeys.all, 'detail', id] as const,
}
