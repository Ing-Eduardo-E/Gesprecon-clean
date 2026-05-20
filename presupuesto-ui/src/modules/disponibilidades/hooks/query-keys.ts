import type { ListarCDPsParams } from '../types'

export const cdpQueryKeys = {
  all: ['cdps'] as const,
  list: (params: ListarCDPsParams) => [...cdpQueryKeys.all, 'list', params] as const,
  detail: (id: string) => [...cdpQueryKeys.all, 'detail', id] as const,
}
