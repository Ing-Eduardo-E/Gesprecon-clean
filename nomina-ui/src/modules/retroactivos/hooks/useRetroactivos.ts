import { useQuery } from '@tanstack/react-query'
import { retroactivosQueryKeys } from './retroactivosQueryKeys'
import { retroactivosService } from '../services/retroactivosService'
import type { ListarRetroactivosParams } from '../types'

export function useRetroactivos(params: ListarRetroactivosParams = {}) {
  return useQuery({
    queryKey: retroactivosQueryKeys.list(params as Record<string, unknown>),
    queryFn: () => retroactivosService.listar(params),
    staleTime: 5 * 60_000,
    placeholderData: (prev) => prev,
  })
}
