import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import {
  asientosService,
  type ListarAsientosParams,
  type CrearAsientoDto,
} from '../services/asientosService'
import { asientosQueryKeys } from './asientosQueryKeys'

export function useListarAsientos(filters: ListarAsientosParams = {}) {
  return useQuery({
    queryKey: asientosQueryKeys.list(filters),
    queryFn: () => asientosService.listarAsientos(filters),
    staleTime: 60_000,
    refetchOnWindowFocus: false,
    placeholderData: (prev) => prev,
  })
}

export function useObtenerAsiento(id: number) {
  return useQuery({
    queryKey: asientosQueryKeys.detail(id),
    queryFn: () => asientosService.obtenerAsiento(id),
    staleTime: 60_000,
    enabled: id > 0,
  })
}

export function useCrearAsiento() {
  const qc = useQueryClient()
  return useMutation({
    mutationFn: (dto: CrearAsientoDto) => asientosService.crearAsiento(dto),
    onSuccess: () => qc.invalidateQueries({ queryKey: asientosQueryKeys.all }),
  })
}

export function useAprobarAsiento() {
  const qc = useQueryClient()
  return useMutation({
    mutationFn: (id: number) => asientosService.aprobarAsiento(id),
    onSuccess: (_, id) => {
      void qc.invalidateQueries({ queryKey: asientosQueryKeys.all })
      void qc.invalidateQueries({ queryKey: asientosQueryKeys.detail(id) })
    },
  })
}

export function useAnularAsiento() {
  const qc = useQueryClient()
  return useMutation({
    mutationFn: ({ id, motivo }: { id: number; motivo: string }) =>
      asientosService.anularAsiento(id, motivo),
    onSuccess: (_, { id }) => {
      void qc.invalidateQueries({ queryKey: asientosQueryKeys.all })
      void qc.invalidateQueries({ queryKey: asientosQueryKeys.detail(id) })
    },
  })
}
