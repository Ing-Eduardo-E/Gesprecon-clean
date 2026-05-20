import type { ListarRPsParams } from '../types'

export const rpQueryKeys = {
  all: ['rps'] as const,
  list: (params: ListarRPsParams) => [...rpQueryKeys.all, 'list', params] as const,
  detail: (id: string) => [...rpQueryKeys.all, 'detail', id] as const,
}
