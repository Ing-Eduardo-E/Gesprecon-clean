/**
 * React Query hooks for Pagos Presupuestales (PP)
 * Provides data fetching, caching, and mutations for PP module
 * 
 * FLUJO SIMPLIFICADO: ELABORADO → PAGADO (con confirmar_pago)
 */
import { useQuery, useMutation, useQueryClient, keepPreviousData } from '@tanstack/react-query'
import { toast } from 'sonner'
import { ppService } from '../services/pp.service'
import type {
  CrearPPData,
  EditarPPData,
  ConfirmarPagoData,
  AnularPPData,
  FiltrosListarPPs
} from '../types/pp.types'

// Cache configuration constants
const CACHE_TIME = {
  SHORT: 30000,    // 30 seconds
  MEDIUM: 60000,   // 1 minute
  LONG: 300000     // 5 minutes
} as const

// Query keys
export const ppQueryKeys = {
  all: ['pps'] as const,
  lists: () => [...ppQueryKeys.all, 'list'] as const,
  list: (filtros: FiltrosListarPPs) => [...ppQueryKeys.lists(), filtros] as const,
  details: () => [...ppQueryKeys.all, 'detail'] as const,
  detail: (id: number) => [...ppQueryKeys.details(), id] as const,
  estadisticas: (vigencia?: number) => [...ppQueryKeys.all, 'estadisticas', vigencia] as const,
  pendientes: () => [...ppQueryKeys.all, 'pendientes'] as const,
}

/**
 * Hook para listar PPs con filtros
 */
export function usePagos(filtros: FiltrosListarPPs = {}) {
  return useQuery({
    queryKey: ppQueryKeys.list(filtros),
    queryFn: () => ppService.listar(filtros),
    staleTime: CACHE_TIME.SHORT,
    // Mantener datos anteriores mientras se cargan nuevos (evita parpadeo)
    placeholderData: keepPreviousData,
  })
}

/**
 * Hook para obtener detalle de un PP
 */
export function usePP(id: number, enabled: boolean = true) {
  return useQuery({
    queryKey: ppQueryKeys.detail(id),
    queryFn: () => ppService.obtenerPorId(id),
    enabled: enabled && !!id,
  })
}

/**
 * Hook para obtener estadísticas de PPs
 */
export function useEstadisticasPP(vigencia?: number) {
  return useQuery({
    queryKey: ppQueryKeys.estadisticas(vigencia),
    queryFn: () => ppService.obtenerEstadisticas(vigencia),
    staleTime: CACHE_TIME.MEDIUM,
  })
}

/**
 * Hook para listar PPs pendientes (ELABORADO)
 */
export function usePPsPendientes() {
  return useQuery({
    queryKey: ppQueryKeys.pendientes(),
    queryFn: () => ppService.listarPendientes(),
    staleTime: CACHE_TIME.SHORT,
  })
}

/**
 * Hook para crear un nuevo PP
 */
export function useCrearPP() {
  const queryClient = useQueryClient()

  return useMutation({
    mutationFn: (data: CrearPPData) => ppService.crear(data),
    onSuccess: (pp) => {
      // Invalidate and refetch
      queryClient.invalidateQueries({ queryKey: ppQueryKeys.lists() })
      queryClient.invalidateQueries({ queryKey: ppQueryKeys.estadisticas() })
      queryClient.invalidateQueries({ queryKey: ['ops-causadas-para-pago'] })
      
      toast.success('PP Creado Exitosamente', {
        description: `Pago Presupuestal ${pp.numero_pp} creado. Valor: $${pp.valor_pago.toLocaleString('es-CO')}`,
      })
    },
    onError: (error) => {
      const errorMsg = error instanceof Error 
        ? error.message 
        : 'Error al crear el Pago Presupuestal'
      
      toast.error('Error al Crear PP', {
        description: errorMsg
      })
    }
  })
}

/**
 * Hook para editar un PP (solo si está en estado ELABORADO)
 */
export function useEditarPP() {
  const queryClient = useQueryClient()

  return useMutation({
    mutationFn: ({ ppId, data }: { ppId: number; data: EditarPPData }) => 
      ppService.editar(ppId, data),
    onSuccess: (pp) => {
      // Invalidate and refetch
      queryClient.invalidateQueries({ queryKey: ppQueryKeys.lists() })
      queryClient.invalidateQueries({ queryKey: ppQueryKeys.detail(pp.id) })
      queryClient.invalidateQueries({ queryKey: ppQueryKeys.estadisticas() })
      
      toast.success('PP Actualizado Exitosamente', {
        description: `Pago Presupuestal ${pp.numero_pp} ha sido actualizado.`,
      })
    },
    onError: (error) => {
      const errorMsg = error instanceof Error 
        ? error.message 
        : 'Error al actualizar el Pago Presupuestal'
      
      toast.error('Error al Editar PP', {
        description: errorMsg
      })
    }
  })
}

/**
 * Hook para confirmar un pago (ELABORADO → PAGADO)
 */
export function useConfirmarPago() {
  const queryClient = useQueryClient()

  return useMutation({
    mutationFn: ({ ppId, data }: { ppId: number; data: ConfirmarPagoData }) => 
      ppService.confirmarPago(ppId, data),
    onSuccess: (response) => {
      const pp = response.data
      queryClient.invalidateQueries({ queryKey: ppQueryKeys.lists() })
      queryClient.invalidateQueries({ queryKey: ppQueryKeys.detail(pp.id) })
      queryClient.invalidateQueries({ queryKey: ppQueryKeys.estadisticas() })
      queryClient.invalidateQueries({ queryKey: ppQueryKeys.pendientes() })
      queryClient.invalidateQueries({ queryKey: ['ops-causadas-para-pago'] })
      
      toast.success('Pago Confirmado Exitosamente', {
        description: `PP ${pp.numero_pp} ha sido marcado como PAGADO`,
      })
    },
    onError: (error) => {
      const errorMsg = error instanceof Error 
        ? error.message 
        : 'Error al confirmar el pago'
      toast.error('Error al Confirmar Pago', {
        description: errorMsg
      })
    }
  })
}

/**
 * Hook para anular un PP (ELABORADO → ANULADO)
 */
export function useAnularPP() {
  const queryClient = useQueryClient()

  return useMutation({
    mutationFn: ({ ppId, data }: { ppId: number; data: AnularPPData }) => 
      ppService.anular(ppId, data),
    onSuccess: (response) => {
      const pp = response.data
      queryClient.invalidateQueries({ queryKey: ppQueryKeys.lists() })
      queryClient.invalidateQueries({ queryKey: ppQueryKeys.detail(pp.id) })
      queryClient.invalidateQueries({ queryKey: ppQueryKeys.estadisticas() })
      queryClient.invalidateQueries({ queryKey: ppQueryKeys.pendientes() })
      queryClient.invalidateQueries({ queryKey: ['ops-causadas-para-pago'] })
      
      toast.success('PP Anulado Exitosamente', {
        description: `PP ${pp.numero_pp} ha sido anulado`,
      })
    },
    onError: (error) => {
      const errorMsg = error instanceof Error 
        ? error.message 
        : 'Error al anular el PP'
      toast.error('Error al Anular PP', {
        description: errorMsg
      })
    }
  })
}

/**
 * Hook para obtener OPs causadas disponibles para crear PP
 */
export function useOPsCausadasParaPago(search?: string, vigencia_fiscal?: number) {
  return useQuery({
    queryKey: ['ops-causadas-para-pago', search, vigencia_fiscal],
    queryFn: () => ppService.obtenerOPsCausadasParaPago(search, vigencia_fiscal),
    staleTime: CACHE_TIME.SHORT,
  })
}
