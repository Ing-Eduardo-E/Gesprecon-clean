import { useQuery } from '@tanstack/react-query'
import { reportesQueryKeys } from './reportesQueryKeys'
import { reportesService } from '../services/reportesService'
import type { ListarReportesParams } from '../services/reportesService'

export function useReportes(params: ListarReportesParams = {}) {
  return useQuery({
    queryKey: reportesQueryKeys.list(params as Record<string, unknown>),
    queryFn: () => reportesService.listar(params),
    staleTime: 2 * 60_000,
    refetchOnWindowFocus: false,
  })
}
