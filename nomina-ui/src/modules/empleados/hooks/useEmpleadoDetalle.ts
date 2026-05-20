import { useQuery } from '@tanstack/react-query'
import { empleadosQueryKeys } from './empleadosQueryKeys'
import { empleadosService } from '../services/empleadosService'

export function useEmpleadoDetalle(id: number) {
  return useQuery({
    queryKey: empleadosQueryKeys.detail(id),
    queryFn: () => empleadosService.obtener(id),
    enabled: id > 0,
    staleTime: 5 * 60_000,
  })
}
