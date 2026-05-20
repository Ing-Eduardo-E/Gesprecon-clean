import { useQuery } from '@tanstack/react-query'
import type { ProblemDetails } from '@/types'
import { notasService } from '../services/notasService'
import { notasQueryKeys } from './queryKeys'
import type { NotaDian, ListarNotasParams, PaginatedResponse } from '../types'

export function useListarNotas(filtros: ListarNotasParams = {}) {
  return useQuery<PaginatedResponse<NotaDian>, ProblemDetails>({
    queryKey: notasQueryKeys.list(filtros),
    queryFn: () => notasService.listar(filtros),
    placeholderData: (prev) => prev,
  })
}

export function useObtenerNota(id: string) {
  return useQuery<NotaDian, ProblemDetails>({
    queryKey: notasQueryKeys.detail(id),
    queryFn: () => notasService.obtener(id),
    enabled: Boolean(id),
    refetchInterval: (query) => {
      const data = query.state.data
      if (!data) return false
      return data.estado === 'ENVIANDO' || data.estado === 'EN_VALIDACION' ? 5_000 : false
    },
  })
}
