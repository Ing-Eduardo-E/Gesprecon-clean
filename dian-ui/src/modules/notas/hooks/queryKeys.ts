import type { ListarNotasParams } from '../types'

export const notasQueryKeys = {
  all: ['notas-dian'] as const,
  lists: () => [...notasQueryKeys.all, 'list'] as const,
  list: (filters: ListarNotasParams) => [...notasQueryKeys.lists(), filters] as const,
  details: () => [...notasQueryKeys.all, 'detail'] as const,
  detail: (id: string) => [...notasQueryKeys.details(), id] as const,
}
