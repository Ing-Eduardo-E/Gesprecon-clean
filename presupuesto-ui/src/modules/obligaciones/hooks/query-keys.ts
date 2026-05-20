import type { ListarOPsParams } from '../types'

export const opQueryKeys = {
  all: ['ops'] as const,
  list: (params: ListarOPsParams) => [...opQueryKeys.all, 'list', params] as const,
  detail: (id: string) => [...opQueryKeys.all, 'detail', id] as const,
}
