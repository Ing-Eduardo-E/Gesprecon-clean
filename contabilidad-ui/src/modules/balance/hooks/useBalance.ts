import { useQuery } from '@tanstack/react-query'
import { balanceService, type ObtenerBalanceParams } from '../services/balanceService'
import { balanceQueryKeys } from './balanceQueryKeys'

export function useBalance(filters: ObtenerBalanceParams = {}) {
  return useQuery({
    queryKey: balanceQueryKeys.balance(filters),
    queryFn: () => balanceService.obtenerBalance(filters),
    staleTime: 60_000,
    refetchOnWindowFocus: false,
  })
}
