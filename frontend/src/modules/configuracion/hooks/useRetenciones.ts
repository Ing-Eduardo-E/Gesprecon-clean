import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { retencionService } from '../services/retencionService'
import type { ConfigRetencionPayload } from '../types/retencion.types'

const retencionKeys = {
  all:    ['retenciones'] as const,
  list:   () => [...retencionKeys.all, 'list'] as const,
  active: () => [...retencionKeys.all, 'activas'] as const,
}

export function useRetenciones() {
  return useQuery({
    queryKey: retencionKeys.list(),
    queryFn:  retencionService.listar,
    staleTime: 5 * 60 * 1000,
  })
}

export function useRetencionesActivas() {
  return useQuery({
    queryKey: retencionKeys.active(),
    queryFn:  retencionService.listarActivas,
    staleTime: 5 * 60 * 1000,
  })
}

export function useCrearRetencion() {
  const qc = useQueryClient()
  return useMutation({
    mutationFn: (payload: ConfigRetencionPayload) => retencionService.crear(payload),
    onSuccess: () => qc.invalidateQueries({ queryKey: retencionKeys.all }),
  })
}

export function useActualizarRetencion() {
  const qc = useQueryClient()
  return useMutation({
    mutationFn: ({ id, payload }: { id: number; payload: Partial<ConfigRetencionPayload> }) =>
      retencionService.actualizar(id, payload),
    onSuccess: () => qc.invalidateQueries({ queryKey: retencionKeys.all }),
  })
}

export function useEliminarRetencion() {
  const qc = useQueryClient()
  return useMutation({
    mutationFn: (id: number) => retencionService.eliminar(id),
    onSuccess: () => qc.invalidateQueries({ queryKey: retencionKeys.all }),
  })
}

export function useToggleRetencion() {
  const qc = useQueryClient()
  return useMutation({
    mutationFn: (id: number) => retencionService.toggle(id),
    onSuccess: () => qc.invalidateQueries({ queryKey: retencionKeys.all }),
  })
}
