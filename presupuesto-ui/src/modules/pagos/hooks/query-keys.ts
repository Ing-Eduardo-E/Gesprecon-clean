import type { ListarPPsParams } from '../types'

export const ppQueryKeys = {
  all: ['pps'] as const,
  list: (params: ListarPPsParams) => [...ppQueryKeys.all, 'list', params] as const,
  detail: (id: string) => [...ppQueryKeys.all, 'detail', id] as const,
}
