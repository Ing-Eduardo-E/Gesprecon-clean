import { useQuery } from '@tanstack/react-query'
import { clientesService } from '../services/clientesService'
import { clientesQueryKeys } from './queryKeys'

export function useObtenerCliente(id: string | null | undefined) {
  return useQuery({
    queryKey: clientesQueryKeys.detail(id ?? ''),
    queryFn:  () => clientesService.obtener(id!),
    enabled:  !!id,
    staleTime: 60_000,
  })
}
