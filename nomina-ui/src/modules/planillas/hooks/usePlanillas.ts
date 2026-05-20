import { useQuery } from '@tanstack/react-query'
import { planillasQueryKeys } from './planillasQueryKeys'
import { planillasService } from '../services/planillasService'
import type { ListarPlanillasParams } from '../services/planillasService'

export function usePlanillas(params: ListarPlanillasParams = {}) {
  return useQuery({
    queryKey: planillasQueryKeys.list(params as Record<string, unknown>),
    queryFn: () => planillasService.listar(params),
    staleTime: 5 * 60_000,
    placeholderData: (prev) => prev,
  })
}
