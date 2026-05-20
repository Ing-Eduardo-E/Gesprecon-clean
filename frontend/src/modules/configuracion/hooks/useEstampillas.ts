import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { estampillaService } from '../services/estampillaService'
import type { ConfigEstampillaPayload } from '../types/estampilla.types'

const estampillaKeys = {
  all:    ['estampillas'] as const,
  list:   () => [...estampillaKeys.all, 'list'] as const,
  active: () => [...estampillaKeys.all, 'activas'] as const,
}

export function useEstampillas() {
  return useQuery({
    queryKey: estampillaKeys.list(),
    queryFn:  estampillaService.listar,
    staleTime: 5 * 60 * 1000,
  })
}

export function useEstampillasActivas() {
  return useQuery({
    queryKey: estampillaKeys.active(),
    queryFn:  estampillaService.listarActivas,
    staleTime: 5 * 60 * 1000,
  })
}

export function useCrearEstampilla() {
  const qc = useQueryClient()
  return useMutation({
    mutationFn: (payload: ConfigEstampillaPayload) => estampillaService.crear(payload),
    onSuccess: () => qc.invalidateQueries({ queryKey: estampillaKeys.all }),
  })
}

export function useActualizarEstampilla() {
  const qc = useQueryClient()
  return useMutation({
    mutationFn: ({ id, payload }: { id: number; payload: Partial<ConfigEstampillaPayload> }) =>
      estampillaService.actualizar(id, payload),
    onSuccess: () => qc.invalidateQueries({ queryKey: estampillaKeys.all }),
  })
}

export function useEliminarEstampilla() {
  const qc = useQueryClient()
  return useMutation({
    mutationFn: (id: number) => estampillaService.eliminar(id),
    onSuccess: () => qc.invalidateQueries({ queryKey: estampillaKeys.all }),
  })
}

export function useToggleEstampilla() {
  const qc = useQueryClient()
  return useMutation({
    mutationFn: (id: number) => estampillaService.toggle(id),
    onSuccess: () => qc.invalidateQueries({ queryKey: estampillaKeys.all }),
  })
}
