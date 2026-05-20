import { useQuery } from '@tanstack/react-query'
import { pilaQueryKeys } from './pilaQueryKeys'
import { pilaService } from '../services/pilaService'
import type { ListarPilaParams } from '../types'

export function usePila(params: ListarPilaParams = {}) {
  return useQuery({
    queryKey: pilaQueryKeys.list(params as Record<string, unknown>),
    queryFn: () => pilaService.listar(params),
    staleTime: 5 * 60_000,
    placeholderData: (prev) => prev,
  })
}
