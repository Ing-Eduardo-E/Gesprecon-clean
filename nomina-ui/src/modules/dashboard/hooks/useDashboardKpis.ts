import { useQuery } from '@tanstack/react-query'
import { dashboardQueryKeys } from './dashboardQueryKeys'
import { dashboardService } from '../services/dashboardService'

export function useDashboardKpis() {
  return useQuery({
    queryKey: dashboardQueryKeys.kpis(),
    queryFn: dashboardService.getKpis,
    staleTime: 5 * 60_000,
    refetchOnWindowFocus: false,
  })
}
