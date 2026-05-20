import { useQuery } from '@tanstack/react-query'
import { novedadesQueryKeys } from './novedadesQueryKeys'
import { novedadesService } from '../services/novedadesService'
import type { ListarNovedadesParams } from '../types'

export function useNovedades(params: ListarNovedadesParams = {}) {
  return useQuery({
    queryKey: novedadesQueryKeys.list(params as Record<string, unknown>),
    queryFn: () => novedadesService.listar(params),
    staleTime: 2 * 60_000,
    placeholderData: (prev) => prev,
  })
}
