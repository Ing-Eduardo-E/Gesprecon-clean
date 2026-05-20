import { useQuery } from '@tanstack/react-query'
import { periodosQueryKeys } from './periodosQueryKeys'
import { periodosService } from '../services/periodosService'

export function usePeriodoDetalle(id: number) {
  return useQuery({
    queryKey: periodosQueryKeys.detail(id),
    queryFn: () => periodosService.obtener(id),
    enabled: id > 0,
    staleTime: 2 * 60_000,
  })
}
