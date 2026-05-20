/**
 * React Query hooks para Vigencias Futuras Presupuestales
 * Provee data fetching, caching y mutations para el módulo
 */
import { useQuery, useMutation, useQueryClient, keepPreviousData } from '@tanstack/react-query'
import { toast } from 'sonner'
import { vigenciasFuturasService } from '../services/vigencias-futuras.service'
import type {
  FiltrosVigenciasFuturas,
  CrearVigenciaFuturaData,
  AprobarVigenciaFuturaData,
  AnularVigenciaFuturaData,
} from '../types/vigencia-futura.types'

const CACHE_TIME = {
  SHORT: 30_000,
  MEDIUM: 60_000,
  LONG: 300_000,
} as const

export const vigenciasFuturasQueryKeys = {
  all: ['vigencias-futuras'] as const,
  lists: () => [...vigenciasFuturasQueryKeys.all, 'list'] as const,
  list: (filtros: FiltrosVigenciasFuturas) => [...vigenciasFuturasQueryKeys.lists(), filtros] as const,
  details: () => [...vigenciasFuturasQueryKeys.all, 'detail'] as const,
  detail: (id: number) => [...vigenciasFuturasQueryKeys.details(), id] as const,
  resumen: (vigencia?: number) => [...vigenciasFuturasQueryKeys.all, 'resumen', vigencia] as const,
}

export function useVigenciasFuturas(filtros: FiltrosVigenciasFuturas = {}) {
  return useQuery({
    queryKey: vigenciasFuturasQueryKeys.list(filtros),
    queryFn: () => vigenciasFuturasService.listar(filtros),
    staleTime: CACHE_TIME.SHORT,
    placeholderData: keepPreviousData,
  })
}

export function useVigenciaFutura(id: number, enabled = true) {
  return useQuery({
    queryKey: vigenciasFuturasQueryKeys.detail(id),
    queryFn: () => vigenciasFuturasService.obtenerPorId(id),
    enabled: enabled && !!id,
  })
}

export function useResumenVigenciasFuturas(vigencia?: number) {
  return useQuery({
    queryKey: vigenciasFuturasQueryKeys.resumen(vigencia),
    queryFn: () => vigenciasFuturasService.obtenerResumen(vigencia),
    staleTime: CACHE_TIME.MEDIUM,
  })
}

export function useCrearVigenciaFutura() {
  const queryClient = useQueryClient()

  return useMutation({
    mutationFn: (data: CrearVigenciaFuturaData) => vigenciasFuturasService.crear(data),
    onSuccess: (vf) => {
      queryClient.invalidateQueries({ queryKey: vigenciasFuturasQueryKeys.lists() })
      queryClient.invalidateQueries({ queryKey: vigenciasFuturasQueryKeys.resumen() })

      toast.success('Vigencia Futura Creada', {
        description: `Autorización ${vf.numero_autorizacion} creada por $${vf.valor_total.toLocaleString('es-CO')}`,
      })
    },
    onError: (error) => {
      const errorMsg = error instanceof Error ? error.message : 'Error al crear la vigencia futura'
      toast.error('Error al Crear Vigencia Futura', { description: errorMsg })
    },
  })
}

export function useAprobarVigenciaFutura() {
  const queryClient = useQueryClient()

  return useMutation({
    mutationFn: ({ id, data }: { id: number; data: AprobarVigenciaFuturaData }) =>
      vigenciasFuturasService.aprobar(id, data),
    onSuccess: (vf) => {
      queryClient.invalidateQueries({ queryKey: vigenciasFuturasQueryKeys.lists() })
      queryClient.invalidateQueries({ queryKey: vigenciasFuturasQueryKeys.detail(vf.id) })
      queryClient.invalidateQueries({ queryKey: vigenciasFuturasQueryKeys.resumen() })

      toast.success('Vigencia Futura Aprobada', {
        description: `Autorización ${vf.numero_autorizacion} aprobada exitosamente.`,
      })
    },
    onError: (error) => {
      const errorMsg = error instanceof Error ? error.message : 'Error al aprobar la vigencia futura'
      toast.error('Error al Aprobar', { description: errorMsg })
    },
  })
}

export function useAnularVigenciaFutura() {
  const queryClient = useQueryClient()

  return useMutation({
    mutationFn: ({ id, data }: { id: number; data: AnularVigenciaFuturaData }) =>
      vigenciasFuturasService.anular(id, data),
    onSuccess: (vf) => {
      queryClient.invalidateQueries({ queryKey: vigenciasFuturasQueryKeys.lists() })
      queryClient.invalidateQueries({ queryKey: vigenciasFuturasQueryKeys.detail(vf.id) })
      queryClient.invalidateQueries({ queryKey: vigenciasFuturasQueryKeys.resumen() })

      toast.success('Vigencia Futura Anulada', {
        description: `Autorización ${vf.numero_autorizacion} anulada.`,
      })
    },
    onError: (error) => {
      const errorMsg = error instanceof Error ? error.message : 'Error al anular la vigencia futura'
      toast.error('Error al Anular', { description: errorMsg })
    },
  })
}
