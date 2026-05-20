/**
 * React Query hooks para Deducciones Presupuestales
 * Gestiona fetching, cache e invalidaciones
 */
import { useQuery, useMutation, useQueryClient, keepPreviousData } from '@tanstack/react-query'
import { toast } from 'sonner'
import { deduccionesService } from '../services/deducciones.service'
import type { FiltrosDeducciones, AcumularDeduccionesData } from '../types/pagos-no-presupuestales.types'

const CACHE_TIME = {
  SHORT: 30_000,
  MEDIUM: 60_000,
} as const

// ── Query keys ─────────────────────────────────────────────────────────

export const deduccionesQueryKeys = {
  all: ['deducciones-np'] as const,
  lists: () => [...deduccionesQueryKeys.all, 'list'] as const,
  list: (filtros: FiltrosDeducciones) => [...deduccionesQueryKeys.lists(), filtros] as const,
  details: () => [...deduccionesQueryKeys.all, 'detail'] as const,
  detail: (id: number) => [...deduccionesQueryKeys.details(), id] as const,
  resumen: (vigencia?: number) => [...deduccionesQueryKeys.all, 'resumen', vigencia] as const,
}

// ── Queries ────────────────────────────────────────────────────────────

export function useDeducciones(filtros: FiltrosDeducciones = {}) {
  return useQuery({
    queryKey: deduccionesQueryKeys.list(filtros),
    queryFn: () => deduccionesService.listar(filtros),
    staleTime: CACHE_TIME.SHORT,
    placeholderData: keepPreviousData,
  })
}

export function useDeduccion(id: number, enabled = true) {
  return useQuery({
    queryKey: deduccionesQueryKeys.detail(id),
    queryFn: () => deduccionesService.obtenerPorId(id),
    enabled: enabled && !!id,
  })
}

export function useResumenDeducciones(vigencia?: number) {
  return useQuery({
    queryKey: deduccionesQueryKeys.resumen(vigencia),
    queryFn: () => deduccionesService.resumen(vigencia),
    staleTime: CACHE_TIME.MEDIUM,
  })
}

// ── Mutations ──────────────────────────────────────────────────────────

export function useAcumularDeducciones() {
  const queryClient = useQueryClient()

  return useMutation({
    mutationFn: (data: AcumularDeduccionesData) => deduccionesService.acumular(data),
    onSuccess: (response) => {
      toast.success(`${response.deducciones_acumuladas} deducciones acumuladas en ${response.grupos.length} grupo(s)`)
      queryClient.invalidateQueries({ queryKey: deduccionesQueryKeys.all })
    },
    onError: (error: { response?: { data?: { detail?: string } } }) => {
      toast.error(error.response?.data?.detail || 'Error al acumular deducciones')
    },
  })
}
