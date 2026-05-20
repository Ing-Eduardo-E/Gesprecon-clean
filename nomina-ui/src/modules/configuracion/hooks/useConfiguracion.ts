import { useQuery } from '@tanstack/react-query'
import { configuracionQueryKeys } from './configuracionQueryKeys'
import { configuracionService } from '../services/configuracionService'

export function useConfiguracion() {
  return useQuery({
    queryKey: configuracionQueryKeys.detail(),
    queryFn: () => configuracionService.obtener(),
    staleTime: 10 * 60_000,
  })
}
