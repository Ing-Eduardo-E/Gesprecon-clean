/**
 * Hooks React Query para Modificaciones Presupuestales
 * Gestión de estado y caché para operaciones con el backend
 */

import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import axios from 'axios'
import { toast } from 'sonner'
import modificacionesService from '../services/modificacionesService'
import type { CrearSolicitudDTO, AprobarSolicitudDTO } from '../types/modificaciones.types'

function getModificacionErrorMessage(error: unknown, fallback: string): string {
  if (axios.isAxiosError(error)) {
    return error.response?.data?.error || error.response?.data?.message || fallback
  }
  if (error instanceof Error) return error.message
  return fallback
}

const QUERY_KEYS = {
  modificaciones: 'modificaciones',
  modificacion: (id: number) => ['modificacion', id],
  estadisticas: (vigencia?: number) => ['modificaciones-estadisticas', vigencia],
  historial: 'modificaciones-historial'
}

/**
 * Hook para obtener lista de modificaciones con filtros
 */
export function useModificaciones(params?: {
  page?: number
  page_size?: number
  vigencia_fiscal?: number
  tipo_modificacion?: string
  estado?: string
  search?: string
}) {
  return useQuery({
    queryKey: [QUERY_KEYS.modificaciones, params],
    queryFn: () => modificacionesService.getSolicitudes(params),
    staleTime: 1 * 60 * 1000, // 1 minuto
  })
}

/**
 * Hook para obtener una modificación específica
 */
export function useModificacion(id: number) {
  return useQuery({
    queryKey: QUERY_KEYS.modificacion(id),
    queryFn: () => modificacionesService.getSolicitud(id),
    enabled: !!id,
    staleTime: 30 * 1000, // 30 segundos
  })
}

/**
 * Hook para crear nueva modificación
 */
export function useCrearModificacion() {
  const queryClient = useQueryClient()

  return useMutation({
    mutationFn: (data: CrearSolicitudDTO) => modificacionesService.crearSolicitud(data),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: [QUERY_KEYS.modificaciones] })
      queryClient.invalidateQueries({ queryKey: QUERY_KEYS.estadisticas() })
      toast.success('Solicitud de modificación creada exitosamente')
    },
    onError: (error: Error) => {
      toast.error(getModificacionErrorMessage(error, 'Error al crear solicitud'))
    }
  })
}

/**
 * Hook para actualizar modificación
 */
export function useActualizarModificacion() {
  const queryClient = useQueryClient()

  return useMutation({
    mutationFn: ({ id, data }: { id: number; data: Partial<CrearSolicitudDTO> }) =>
      modificacionesService.actualizarSolicitud(id, data),
    onSuccess: (_, variables) => {
      queryClient.invalidateQueries({ queryKey: [QUERY_KEYS.modificaciones] })
      queryClient.invalidateQueries({ queryKey: QUERY_KEYS.modificacion(variables.id) })
      toast.success('Modificación actualizada exitosamente')
    },
    onError: (error: Error) => {
      toast.error(getModificacionErrorMessage(error, 'Error al actualizar modificación'))
    }
  })
}

/**
 * Hook para eliminar modificación
 */
export function useEliminarModificacion() {
  const queryClient = useQueryClient()

  return useMutation({
    mutationFn: (id: number) => modificacionesService.eliminarSolicitud(id),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: [QUERY_KEYS.modificaciones] })
      queryClient.invalidateQueries({ queryKey: QUERY_KEYS.estadisticas() })
      toast.success('Modificación eliminada exitosamente')
    },
    onError: (error: Error) => {
      toast.error(getModificacionErrorMessage(error, 'Error al eliminar modificación'))
    }
  })
}

/**
 * Hook para aprobar o rechazar modificación
 */
export function useAprobarModificacion() {
  const queryClient = useQueryClient()

  return useMutation({
    mutationFn: ({ id, data }: { id: number; data: AprobarSolicitudDTO }) =>
      modificacionesService.aprobarSolicitud(id, data),
    onSuccess: (_, variables) => {
      queryClient.invalidateQueries({ queryKey: [QUERY_KEYS.modificaciones] })
      queryClient.invalidateQueries({ queryKey: QUERY_KEYS.modificacion(variables.id) })
      queryClient.invalidateQueries({ queryKey: QUERY_KEYS.estadisticas() })
      toast.success('Modificación procesada exitosamente')
    },
    onError: (error: Error) => {
      toast.error(getModificacionErrorMessage(error, 'Error al procesar modificación'))
    }
  })
}

/**
 * Hook para ejecutar modificación (actualizar rubros)
 */
export function useEjecutarModificacion() {
  const queryClient = useQueryClient()

  return useMutation({
    mutationFn: (id: number) => modificacionesService.ejecutarModificacion(id),
    onSuccess: (_, id) => {
      queryClient.invalidateQueries({ queryKey: [QUERY_KEYS.modificaciones] })
      queryClient.invalidateQueries({ queryKey: QUERY_KEYS.modificacion(id) })
      queryClient.invalidateQueries({ queryKey: QUERY_KEYS.estadisticas() })
      toast.success('Modificación ejecutada exitosamente - Rubros actualizados')
    },
    onError: (error: Error) => {
      toast.error(getModificacionErrorMessage(error, 'Error al ejecutar modificación'))
    }
  })
}

/**
 * Hook para obtener estadísticas
 */
export function useEstadisticasModificaciones(vigencia_fiscal?: number) {
  return useQuery({
    queryKey: QUERY_KEYS.estadisticas(vigencia_fiscal),
    queryFn: () => modificacionesService.getEstadisticas(vigencia_fiscal),
    staleTime: 2 * 60 * 1000, // 2 minutos
  })
}

/**
 * Hook para obtener historial
 */
export function useHistorialModificaciones(params?: {
  vigencia_fiscal?: number
  fecha_inicio?: string
  fecha_fin?: string
}) {
  return useQuery({
    queryKey: [QUERY_KEYS.historial, params],
    queryFn: () => modificacionesService.getHistorial(params),
    staleTime: 5 * 60 * 1000, // 5 minutos
  })
}
