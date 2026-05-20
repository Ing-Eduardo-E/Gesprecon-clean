import type { ListarClientesParams } from '../types'

export const clientesQueryKeys = {
  all:    ['clientes'] as const,
  list:   (filters: ListarClientesParams) =>
            [...clientesQueryKeys.all, 'list', filters] as const,
  detail: (id: string) =>
            [...clientesQueryKeys.all, 'detail', id] as const,
} as const
