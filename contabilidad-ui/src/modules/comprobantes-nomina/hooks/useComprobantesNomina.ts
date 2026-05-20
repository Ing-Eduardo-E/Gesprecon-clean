import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import {
  comprobantesNominaService,
  type ListarComprobantesNominaParams,
} from '../services/comprobantesNominaService'
import { comprobantesNominaQueryKeys } from './comprobantesNominaQueryKeys'

export function useComprobantesNomina(filters: ListarComprobantesNominaParams = {}) {
  return useQuery({
    queryKey: comprobantesNominaQueryKeys.list(filters),
    queryFn: () => comprobantesNominaService.listar(filters),
    staleTime: 60_000,
    refetchOnWindowFocus: false,
    placeholderData: (prev) => prev,
  })
}

export function useContabilizarComprobanteNomina() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: (id: number) => comprobantesNominaService.contabilizar(id),
    onSuccess: () => {
      void queryClient.invalidateQueries({ queryKey: comprobantesNominaQueryKeys.all })
    },
  })
}
