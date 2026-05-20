import { useQuery } from '@tanstack/react-query'
import { empleadosQueryKeys } from './empleadosQueryKeys'
import { empleadosService } from '../services/empleadosService'
import type { ListarEmpleadosParams } from '../types'

export function useEmpleados(params: ListarEmpleadosParams = {}) {
  return useQuery({
    queryKey: empleadosQueryKeys.list(params as Record<string, unknown>),
    queryFn: () => empleadosService.listar(params),
    staleTime: 5 * 60_000,
    placeholderData: (prev) => prev,
  })
}
