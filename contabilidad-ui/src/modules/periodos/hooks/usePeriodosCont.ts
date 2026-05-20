import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { periodosContService, type ListarPeriodosParams } from '../services/periodosContService'
import { periodosContQueryKeys } from './periodosContQueryKeys'

export function useListarPeriodos(filters: ListarPeriodosParams = {}) {
  return useQuery({
    queryKey: periodosContQueryKeys.list(filters),
    queryFn: () => periodosContService.listarPeriodos(filters),
    staleTime: 60_000,
    refetchOnWindowFocus: false,
    placeholderData: (prev) => prev,
  })
}

export function useCerrarPeriodo() {
  const qc = useQueryClient()
  return useMutation({
    mutationFn: (id: number) => periodosContService.cerrarPeriodo(id),
    onSuccess: () => qc.invalidateQueries({ queryKey: periodosContQueryKeys.all }),
  })
}

export function useAbrirPeriodo() {
  const qc = useQueryClient()
  return useMutation({
    mutationFn: (id: number) => periodosContService.abrirPeriodo(id),
    onSuccess: () => qc.invalidateQueries({ queryKey: periodosContQueryKeys.all }),
  })
}
