/**
 * React Query hooks para Órdenes de Pago No Presupuestal
 * Gestiona fetching, cache, mutations e invalidaciones
 */
import { useQuery, useMutation, useQueryClient, keepPreviousData } from '@tanstack/react-query'
import { toast } from 'sonner'
import { ordenesPagoNPService } from '../services/ordenes-pago.service'
import { deduccionesQueryKeys } from './useDeducciones'
import type {
  FiltrosOrdenesPago,
  CrearOrdenPagoData,
  PagarOrdenData,
  AnularOrdenData,
} from '../types/pagos-no-presupuestales.types'

const CACHE_TIME = {
  SHORT: 30_000,
} as const

// ── Query keys ─────────────────────────────────────────────────────────

export const ordenesPagoNPQueryKeys = {
  all: ['ordenes-pago-np'] as const,
  lists: () => [...ordenesPagoNPQueryKeys.all, 'list'] as const,
  list: (filtros: FiltrosOrdenesPago) => [...ordenesPagoNPQueryKeys.lists(), filtros] as const,
  details: () => [...ordenesPagoNPQueryKeys.all, 'detail'] as const,
  detail: (id: number) => [...ordenesPagoNPQueryKeys.details(), id] as const,
}

// ── Queries ────────────────────────────────────────────────────────────

export function useOrdenesPagoNP(filtros: FiltrosOrdenesPago = {}) {
  return useQuery({
    queryKey: ordenesPagoNPQueryKeys.list(filtros),
    queryFn: () => ordenesPagoNPService.listar(filtros),
    staleTime: CACHE_TIME.SHORT,
    placeholderData: keepPreviousData,
  })
}

export function useOrdenPagoNP(id: number, enabled = true) {
  return useQuery({
    queryKey: ordenesPagoNPQueryKeys.detail(id),
    queryFn: () => ordenesPagoNPService.obtenerPorId(id),
    enabled: enabled && !!id,
  })
}

// ── Mutations ──────────────────────────────────────────────────────────

export function useCrearOrdenPagoNP() {
  const queryClient = useQueryClient()

  return useMutation({
    mutationFn: (data: CrearOrdenPagoData) => ordenesPagoNPService.crear(data),
    onSuccess: (orden) => {
      toast.success(`Orden de pago ${orden.numero_orden} creada exitosamente`)
      queryClient.invalidateQueries({ queryKey: ordenesPagoNPQueryKeys.all })
      queryClient.invalidateQueries({ queryKey: deduccionesQueryKeys.all })
    },
    onError: (error: { response?: { data?: { detail?: string } } }) => {
      toast.error(error.response?.data?.detail || 'Error al crear orden de pago')
    },
  })
}

export function usePagarOrdenNP() {
  const queryClient = useQueryClient()

  return useMutation({
    mutationFn: ({ id, data }: { id: number; data: PagarOrdenData }) =>
      ordenesPagoNPService.pagar(id, data),
    onSuccess: (orden) => {
      toast.success(`Orden ${orden.numero_orden} pagada exitosamente`)
      queryClient.invalidateQueries({ queryKey: ordenesPagoNPQueryKeys.all })
      queryClient.invalidateQueries({ queryKey: deduccionesQueryKeys.all })
    },
    onError: (error: { response?: { data?: { detail?: string } } }) => {
      toast.error(error.response?.data?.detail || 'Error al registrar pago')
    },
  })
}

export function useAnularOrdenNP() {
  const queryClient = useQueryClient()

  return useMutation({
    mutationFn: ({ id, data }: { id: number; data: AnularOrdenData }) =>
      ordenesPagoNPService.anular(id, data),
    onSuccess: (orden) => {
      toast.success(`Orden ${orden.numero_orden} anulada`)
      queryClient.invalidateQueries({ queryKey: ordenesPagoNPQueryKeys.all })
      queryClient.invalidateQueries({ queryKey: deduccionesQueryKeys.all })
    },
    onError: (error: { response?: { data?: { detail?: string } } }) => {
      toast.error(error.response?.data?.detail || 'Error al anular orden')
    },
  })
}
