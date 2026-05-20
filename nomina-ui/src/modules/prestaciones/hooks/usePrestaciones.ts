import { useQuery } from '@tanstack/react-query'
import { prestacionesQueryKeys } from './prestacionesQueryKeys'
import { prestacionesService } from '../services/prestacionesService'
import type { ListarPrestacionesParams } from '../types'

export function usePrestaciones(params: ListarPrestacionesParams = {}) {
  return useQuery({
    queryKey: prestacionesQueryKeys.list(params as Record<string, unknown>),
    queryFn: () => prestacionesService.listar(params),
    staleTime: 5 * 60_000,
    placeholderData: (prev) => prev,
  })
}
