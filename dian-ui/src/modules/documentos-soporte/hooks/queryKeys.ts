import type { ListarDocumentosParams } from '../types'

export const documentosSoporteQueryKeys = {
  all: ['documentos-soporte'] as const,
  lists: () => [...documentosSoporteQueryKeys.all, 'list'] as const,
  list: (filters: ListarDocumentosParams) =>
    [...documentosSoporteQueryKeys.lists(), filters] as const,
  details: () => [...documentosSoporteQueryKeys.all, 'detail'] as const,
  detail: (id: string) => [...documentosSoporteQueryKeys.details(), id] as const,
}
