/**
 * Hooks TanStack Query para DRXC - Documento de Recaudo por Clasificar
 */

import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { DRXCService } from '../services'
import type {
  FiltrosDRXC,
  CrearDRXCData,
  ClasificarDRXCData,
  AnularDRXCData,
} from '../types'

// Query keys factory
export const drxcQueryKeys = {
  all: ['ingresos', 'drxc'] as const,
  list: (filtros?: FiltrosDRXC) => [...drxcQueryKeys.all, 'list', filtros] as const,
  detail: (id: number) => [...drxcQueryKeys.all, 'detail', id] as const,
  resumen: () => [...drxcQueryKeys.all, 'resumen'] as const,
}

/**
 * Hook para listar DRXC con filtros
 */
export const useDRXCList = (filtros?: FiltrosDRXC) => {
  return useQuery({
    queryKey: drxcQueryKeys.list(filtros),
    queryFn: () => DRXCService.getDRXCs(filtros),
    staleTime: 1000 * 60 * 2,
  })
}

/**
 * Hook para detalle de un DRXC específico
 */
export const useDRXCDetail = (id: number) => {
  return useQuery({
    queryKey: drxcQueryKeys.detail(id),
    queryFn: () => DRXCService.getDRXCById(id),
    enabled: !!id,
  })
}

/**
 * Hook para resumen estadístico de DRXC
 */
export const useDRXCResumen = () => {
  return useQuery({
    queryKey: drxcQueryKeys.resumen(),
    queryFn: () => DRXCService.getResumenDRXC(),
    staleTime: 1000 * 60 * 5,
  })
}

/**
 * Hook para crear un nuevo DRXC
 */
export const useCrearDRXC = () => {
  const queryClient = useQueryClient()

  return useMutation({
    mutationFn: (data: CrearDRXCData) => DRXCService.crearDRXC(data),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: drxcQueryKeys.all })
    },
  })
}

/**
 * Hook para clasificar un DRXC
 */
export const useClasificarDRXC = () => {
  const queryClient = useQueryClient()

  return useMutation({
    mutationFn: ({ id, data }: { id: number; data: ClasificarDRXCData }) =>
      DRXCService.clasificarDRXC(id, data),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: drxcQueryKeys.all })
      // Invalidar también recaudos/reconocidos por posible generación
      queryClient.invalidateQueries({ queryKey: ['ingresos', 'recaudados'] })
      queryClient.invalidateQueries({ queryKey: ['ingresos', 'reconocidos'] })
    },
  })
}

/**
 * Hook para anular un DRXC
 */
export const useAnularDRXC = () => {
  const queryClient = useQueryClient()

  return useMutation({
    mutationFn: ({ id, data }: { id: number; data: AnularDRXCData }) =>
      DRXCService.anularDRXC(id, data),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: drxcQueryKeys.all })
    },
  })
}
