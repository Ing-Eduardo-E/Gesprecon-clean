import { useQuery } from '@tanstack/react-query'
import { clientesService } from '../services/clientesService'
import { clientesQueryKeys } from './queryKeys'
import type { ListarClientesParams } from '../types'

export function useListarClientes(filtros: ListarClientesParams = {}) {
  return useQuery({
    queryKey: clientesQueryKeys.list(filtros),
    queryFn:  () => clientesService.listar(filtros),
    staleTime: 60_000,
    placeholderData: (prev) => prev,
  })
}
