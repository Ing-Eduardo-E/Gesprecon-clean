import { useQuery } from '@tanstack/react-query'
import { periodosQueryKeys } from './periodosQueryKeys'
import { periodosService } from '../services/periodosService'
import type { ListarPeriodosParams } from '../types'

export function usePeriodos(params: ListarPeriodosParams = {}) {
  return useQuery({
    queryKey: periodosQueryKeys.list(params as Record<string, unknown>),
    queryFn: () => periodosService.listar(params),
    staleTime: 2 * 60_000,
    placeholderData: (prev) => prev,
  })
}
