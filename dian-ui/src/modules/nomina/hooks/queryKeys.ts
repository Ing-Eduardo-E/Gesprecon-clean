import type { ListarEnviosParams } from '../types'

export const enviosDianQueryKeys = {
  all: ['envios-dian'] as const,
  lists: () => [...enviosDianQueryKeys.all, 'list'] as const,
  list: (filters: ListarEnviosParams) => [...enviosDianQueryKeys.lists(), filters] as const,
  details: () => [...enviosDianQueryKeys.all, 'detail'] as const,
  detail: (id: string) => [...enviosDianQueryKeys.details(), id] as const,
}
