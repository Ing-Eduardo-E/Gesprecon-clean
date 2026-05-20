/**
 * React Query hooks para Reservas Presupuestales y Cuentas por Pagar
 * Provee data fetching, caching y mutations para el modulo de reservas
 */
import { useQuery, useMutation, useQueryClient, keepPreviousData } from '@tanstack/react-query'
import { toast } from 'sonner'
import { reservasService } from '../services/reservas.service'
import type {
  FiltrosReservas,
  ConstituirReservasData,
  EjecutarReservaData,
  CancelarReservaData,
  LimitesReservasResponse,
} from '../types/reserva.types'

const CACHE_TIME = {
  SHORT: 30_000,
  MEDIUM: 60_000,
  LONG: 300_000,
} as const

export const reservasQueryKeys = {
  all: ['reservas'] as const,
  lists: () => [...reservasQueryKeys.all, 'list'] as const,
  list: (filtros: FiltrosReservas) => [...reservasQueryKeys.lists(), filtros] as const,
  details: () => [...reservasQueryKeys.all, 'detail'] as const,
  detail: (id: number) => [...reservasQueryKeys.details(), id] as const,
  resumen: (vigencia?: number) => [...reservasQueryKeys.all, 'resumen', vigencia] as const,
  limites: (vigencia?: number) => [...reservasQueryKeys.all, 'limites', vigencia] as const,
}

export function useReservas(filtros: FiltrosReservas = {}) {
  return useQuery({
    queryKey: reservasQueryKeys.list(filtros),
    queryFn: () => reservasService.listar(filtros),
    staleTime: CACHE_TIME.SHORT,
    placeholderData: keepPreviousData,
  })
}

export function useReserva(id: number, enabled = true) {
  return useQuery({
    queryKey: reservasQueryKeys.detail(id),
    queryFn: () => reservasService.obtenerPorId(id),
    enabled: enabled && !!id,
  })
}

export function useResumenReservas(vigenciaEjecucion?: number) {
  return useQuery({
    queryKey: reservasQueryKeys.resumen(vigenciaEjecucion),
    queryFn: () => reservasService.obtenerResumen(vigenciaEjecucion!),
    enabled: !!vigenciaEjecucion,
    staleTime: CACHE_TIME.MEDIUM,
  })
}

export function useValidarLimites(vigenciaOrigen?: number) {
  return useQuery<LimitesReservasResponse>({
    queryKey: reservasQueryKeys.limites(vigenciaOrigen),
    queryFn: () => reservasService.validarLimites(vigenciaOrigen!),
    enabled: !!vigenciaOrigen,
    staleTime: CACHE_TIME.LONG,
  })
}

export function useConstituirReservas() {
  const queryClient = useQueryClient()

  return useMutation({
    mutationFn: (data: ConstituirReservasData) => reservasService.constituir(data),
    onSuccess: (response) => {
      queryClient.invalidateQueries({ queryKey: reservasQueryKeys.lists() })
      queryClient.invalidateQueries({ queryKey: reservasQueryKeys.resumen() })

      toast.success('Reservas Constituidas', {
        description: `${response.resumen.reservas_creadas} reservas y ${response.resumen.cuentas_pagar_creadas} cuentas por pagar creadas. Total: $${Number(response.resumen.valor_total).toLocaleString('es-CO')}`,
      })
    },
    onError: (error) => {
      const errorMsg = error instanceof Error ? error.message : 'Error al constituir reservas'
      toast.error('Error al Constituir Reservas', { description: errorMsg })
    },
  })
}

export function useEjecutarReserva() {
  const queryClient = useQueryClient()

  return useMutation({
    mutationFn: ({ id, data }: { id: number; data: EjecutarReservaData }) =>
      reservasService.ejecutar(id, data),
    onSuccess: (reserva) => {
      queryClient.invalidateQueries({ queryKey: reservasQueryKeys.lists() })
      queryClient.invalidateQueries({ queryKey: reservasQueryKeys.detail(reserva.id) })
      queryClient.invalidateQueries({ queryKey: reservasQueryKeys.resumen() })

      toast.success('Reserva Ejecutada', {
        description: `Reserva ${reserva.numero_reserva} ejecutada. Pendiente: $${reserva.valor_pendiente.toLocaleString('es-CO')}`,
      })
    },
    onError: (error) => {
      const errorMsg = error instanceof Error ? error.message : 'Error al ejecutar la reserva'
      toast.error('Error al Ejecutar Reserva', { description: errorMsg })
    },
  })
}

export function useCancelarReserva() {
  const queryClient = useQueryClient()

  return useMutation({
    mutationFn: ({ id, data }: { id: number; data: CancelarReservaData }) =>
      reservasService.cancelar(id, data),
    onSuccess: (reserva) => {
      queryClient.invalidateQueries({ queryKey: reservasQueryKeys.lists() })
      queryClient.invalidateQueries({ queryKey: reservasQueryKeys.detail(reserva.id) })
      queryClient.invalidateQueries({ queryKey: reservasQueryKeys.resumen() })

      toast.success('Reserva Cancelada', {
        description: `Reserva ${reserva.numero_reserva} cancelada. Valor liberado al presupuesto.`,
      })
    },
    onError: (error) => {
      const errorMsg = error instanceof Error ? error.message : 'Error al cancelar la reserva'
      toast.error('Error al Cancelar Reserva', { description: errorMsg })
    },
  })
}

export function useFenecerReserva() {
  const queryClient = useQueryClient()

  return useMutation({
    mutationFn: ({ id, justificacion }: { id: number; justificacion?: string }) =>
      reservasService.fenecer(id, justificacion),
    onSuccess: (reserva) => {
      queryClient.invalidateQueries({ queryKey: reservasQueryKeys.lists() })
      queryClient.invalidateQueries({ queryKey: reservasQueryKeys.detail(reserva.id) })
      queryClient.invalidateQueries({ queryKey: reservasQueryKeys.resumen() })

      toast.success('Reserva Fenecida', {
        description: `Reserva ${reserva.numero_reserva} fenecida. Saldo pendiente liberado al presupuesto.`,
      })
    },
    onError: (error) => {
      const errorMsg = error instanceof Error ? error.message : 'Error al fenecer la reserva'
      toast.error('Error al Fenecer Reserva', { description: errorMsg })
    },
  })
}

export function useFenecerVencidas() {
  const queryClient = useQueryClient()

  return useMutation({
    mutationFn: () => reservasService.fenecerVencidas(),
    onSuccess: (response) => {
      queryClient.invalidateQueries({ queryKey: reservasQueryKeys.lists() })
      queryClient.invalidateQueries({ queryKey: reservasQueryKeys.resumen() })

      toast.success('Reservas Vencidas Fenecidas', {
        description: `${response.fenecidas} reservas fenecidas. Valor liberado: $${Number(response.valor_liberado).toLocaleString('es-CO')}`,
      })
    },
    onError: (error) => {
      const errorMsg = error instanceof Error ? error.message : 'Error al fenecer reservas vencidas'
      toast.error('Error al Fenecer Vencidas', { description: errorMsg })
    },
  })
}
