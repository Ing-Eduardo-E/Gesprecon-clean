import { useQuery } from '@tanstack/react-query'
import type { ProblemDetails } from '@/types'
import { nominaElectronicaService } from '../services/nominaElectronicaService'
import { enviosDianQueryKeys } from './queryKeys'
import type { EnvioDian, ListarEnviosParams, PaginatedResponse } from '../types'

export function useListarEnvios(filtros: ListarEnviosParams = {}) {
  return useQuery<PaginatedResponse<EnvioDian>, ProblemDetails>({
    queryKey: enviosDianQueryKeys.list(filtros),
    queryFn: () => nominaElectronicaService.listar(filtros),
    placeholderData: (prev) => prev,
    refetchInterval: (query) => {
      const data = query.state.data
      if (!data) return false
      const hasInFlight = data.results.some(
        (e) => e.estado === 'ENVIANDO' || e.estado === 'EN_VALIDACION',
      )
      return hasInFlight ? 5_000 : 30_000
    },
  })
}

export function useObtenerEnvio(id: string) {
  return useQuery<EnvioDian, ProblemDetails>({
    queryKey: enviosDianQueryKeys.detail(id),
    queryFn: () => nominaElectronicaService.obtener(id),
    enabled: Boolean(id),
    refetchInterval: (query) => {
      const data = query.state.data
      if (!data) return false
      return data.estado === 'ENVIANDO' || data.estado === 'EN_VALIDACION' ? 5_000 : false
    },
  })
}
