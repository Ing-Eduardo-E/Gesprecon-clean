import { useQuery } from '@tanstack/react-query'
import { planCuentasService, type ListarCuentasParams } from '../services/planCuentasService'
import { planCuentasQueryKeys } from './planCuentasQueryKeys'

export function useListarCuentas(filters: ListarCuentasParams = {}) {
  return useQuery({
    queryKey: planCuentasQueryKeys.list(filters),
    queryFn: () => planCuentasService.listarCuentas(filters),
    staleTime: 5 * 60_000,
    refetchOnWindowFocus: false,
    placeholderData: (prev) => prev,
  })
}

export function useObtenerCuenta(id: number) {
  return useQuery({
    queryKey: planCuentasQueryKeys.detail(id),
    queryFn: () => planCuentasService.obtenerCuenta(id),
    staleTime: 5 * 60_000,
    enabled: id > 0,
  })
}
