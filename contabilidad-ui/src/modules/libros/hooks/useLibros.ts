import { useQuery } from '@tanstack/react-query'
import { librosService, type ListarLibroParams } from '../services/librosService'
import { librosQueryKeys } from './librosQueryKeys'

export function useLibroMayor(filters: ListarLibroParams = {}) {
  return useQuery({
    queryKey: librosQueryKeys.libroMayor(filters),
    queryFn: () => librosService.obtenerLibroMayor(filters),
    staleTime: 60_000,
    refetchOnWindowFocus: false,
    placeholderData: (prev) => prev,
    enabled:
      (filters.cuenta_id !== undefined && filters.cuenta_id > 0) ||
      Boolean(filters.fecha_desde),
  })
}
