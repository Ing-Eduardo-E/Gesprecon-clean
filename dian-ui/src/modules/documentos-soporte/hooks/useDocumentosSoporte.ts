import { useQuery } from '@tanstack/react-query'
import type { ProblemDetails } from '@/types'
import { documentosSoporteService } from '../services/documentosSoporteService'
import { documentosSoporteQueryKeys } from './queryKeys'
import type { DocumentoSoporte, ListarDocumentosParams, PaginatedResponse } from '../types'

export function useListarDocumentos(filtros: ListarDocumentosParams = {}) {
  return useQuery<PaginatedResponse<DocumentoSoporte>, ProblemDetails>({
    queryKey: documentosSoporteQueryKeys.list(filtros),
    queryFn: () => documentosSoporteService.listar(filtros),
    placeholderData: (prev) => prev,
  })
}

export function useObtenerDocumento(id: string) {
  return useQuery<DocumentoSoporte, ProblemDetails>({
    queryKey: documentosSoporteQueryKeys.detail(id),
    queryFn: () => documentosSoporteService.obtener(id),
    enabled: Boolean(id),
    refetchInterval: (query) => {
      const data = query.state.data
      if (!data) return false
      return data.estado === 'ENVIANDO' || data.estado === 'EN_VALIDACION' ? 5_000 : false
    },
  })
}
