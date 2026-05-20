import { useQuery } from '@tanstack/react-query'
import { rubrosNominaQueryKeys } from './rubrosNominaQueryKeys'
import { rubrosNominaService } from '../services/rubrosNominaService'
import type { ListarRubrosNominaParams } from '../services/rubrosNominaService'

export function useRubrosNomina(params: ListarRubrosNominaParams = {}) {
  return useQuery({
    queryKey: rubrosNominaQueryKeys.list(params as Record<string, unknown>),
    queryFn: () => rubrosNominaService.listar(params),
    staleTime: 10 * 60_000,
    placeholderData: (prev) => prev,
  })
}
