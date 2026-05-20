/**
 * Hooks de React Query para operaciones de CDP
 * Maneja el estado del servidor y cache para los CDPs
 */

import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { toast } from 'sonner'
import cdpService from '../services/cdpService'
import type { CambiarEstadoCDP, CDPFormData } from '../types/cdp.types'
import type { ListarCDPsParams } from '../services/cdp.types.service'
import { getTodayISO } from '@/utils/dateUtils'
import { logger } from '@/utils/logger'

// Keys para las queries
export const cdpQueryKeys = {
  all: ['cdps'] as const,
  lists: () => [...cdpQueryKeys.all, 'list'] as const,
  list: (filters: ListarCDPsParams) => [...cdpQueryKeys.lists(), filters] as const,
  details: () => [...cdpQueryKeys.all, 'detail'] as const,
  detail: (id: number) => [...cdpQueryKeys.details(), id] as const,
  estadisticas: (filtros: ListarCDPsParams) => [...cdpQueryKeys.all, 'estadisticas', filtros] as const,
  verificacion: (rubroId: number, valor: number) => 
    [...cdpQueryKeys.all, 'verificacion', rubroId, valor] as const,
}

/**
 * Hook para obtener lista paginada de CDPs
 */
export function useListarCDPs(filtros: {
  page?: number
  page_size?: number
  search?: string
  estado?: string
  rubro_presupuestal_id?: number
  fecha_inicio?: string
  fecha_fin?: string
  tipo_operacion?: string
  vigencia?: number
  beneficiario?: string
  aprobado_por?: number
} = {}) {
  return useQuery({
    queryKey: cdpQueryKeys.list(filtros),
    queryFn: () => cdpService.listarCDPs(filtros),
    staleTime: 5 * 60 * 1000, // 5 minutos
    refetchOnWindowFocus: false,
    placeholderData: (previousData) => previousData,
  })
}

/**
 * Hook para obtener un CDP específico
 */
export function useObtenerCDP(id: number, enabled: boolean = true) {
  return useQuery({
    queryKey: cdpQueryKeys.detail(id),
    queryFn: () => cdpService.obtenerCDP(id),
    enabled: enabled && !!id,
    staleTime: 5 * 60 * 1000,
    refetchOnWindowFocus: false,
  })
}

/**
 * Hook para obtener estadísticas de CDPs
 */
export function useEstadisticasCDP(filtros: {
  fecha_inicio?: string
  fecha_fin?: string
  vigencia?: number
} = {}) {
  return useQuery({
    queryKey: cdpQueryKeys.estadisticas(filtros),
    queryFn: () => cdpService.obtenerEstadisticas(filtros),
    staleTime: 2 * 60 * 1000, // 2 minutos para estadísticas
    refetchOnWindowFocus: false,
  })
}

/**
 * Hook para verificar disponibilidad presupuestal
 */
export function useVerificarDisponibilidad() {
  return useMutation({
    mutationFn: ({ rubroId, valor }: { rubroId: number; valor: number }) =>
      cdpService.verificarDisponibilidad(rubroId, valor),
  })
}

/**
 * Hook para crear un nuevo CDP
 */
export function useCrearCDP() {
  const queryClient = useQueryClient()

  return useMutation({
    mutationFn: (data: CDPFormData) => cdpService.crearCDP(data),
    onSuccess: () => {
      // Invalidar queries de forma más suave después de un pequeño delay
      setTimeout(() => {
        queryClient.invalidateQueries({ queryKey: cdpQueryKeys.lists() })
        queryClient.invalidateQueries({ queryKey: cdpQueryKeys.estadisticas({}) })
      }, 100) // Delay muy pequeño para evitar conflictos
    },
    onError: (error: unknown) => {
      const err = error as { response?: { data?: unknown }; message?: string }
      logger.error('❌ Error al crear CDP:', err?.response?.data)
      logger.error('❌ Error al crear CDP:', err?.message)
      // Dejamos que el componente maneje los mensajes de error
    },
  })
}

/**
 * Hook para actualizar un CDP existente
 */
export function useActualizarCDP() {
  const queryClient = useQueryClient()

  return useMutation({
    mutationFn: ({ id, data }: { id: number; data: Partial<CDPFormData> }) =>
      cdpService.actualizarCDP(id, data),
    onSuccess: (data, variables) => {
      // Actualizar el cache del CDP específico
      queryClient.setQueryData(cdpQueryKeys.detail(variables.id), data)
      
      // Invalidar listas para refrescar
      queryClient.invalidateQueries({ queryKey: cdpQueryKeys.lists() })
      queryClient.invalidateQueries({ queryKey: cdpQueryKeys.estadisticas({}) })
      
      toast.success(`CDP ${data.numero_cdp || variables.id} actualizado exitosamente`)
    },
    onError: (error: Error) => {
      toast.error(`Error al actualizar CDP: ${error.message}`)
    },
  })
}

/**
 * Hook para eliminar un CDP
 */
export function useEliminarCDP() {
  const queryClient = useQueryClient()

  return useMutation({
    mutationFn: (id: number) => cdpService.eliminarCDP(id),
    onSuccess: (_, id) => {
      // Remover del cache
      queryClient.removeQueries({ queryKey: cdpQueryKeys.detail(id) })
      
      // Invalidar listas
      queryClient.invalidateQueries({ queryKey: cdpQueryKeys.lists() })
      queryClient.invalidateQueries({ queryKey: cdpQueryKeys.estadisticas({}) })
      
      toast.success('CDP eliminado exitosamente')
    },
    onError: (error: Error) => {
      toast.error(`Error al eliminar CDP: ${error.message}`)
    },
  })
}

/**
 * Hook para cambiar estado de un CDP
 */
export function useCambiarEstadoCDP() {
  const queryClient = useQueryClient()

  return useMutation({
    mutationFn: ({ id, data }: { id: number; data: CambiarEstadoCDP }) =>
      cdpService.cambiarEstado(id, data),
    onSuccess: (data, variables) => {
      // Actualizar el cache del CDP específico
      queryClient.setQueryData(cdpQueryKeys.detail(variables.id), data)
      
      // Invalidar listas para refrescar
      queryClient.invalidateQueries({ queryKey: cdpQueryKeys.lists() })
      queryClient.invalidateQueries({ queryKey: cdpQueryKeys.estadisticas({}) })
      
      toast.success(`Estado del CDP cambiado a ${data.estado}`)
    },
    onError: (error: Error) => {
      toast.error(`Error al cambiar estado: ${error.message}`)
    },
  })
}

/**
 * Hook para expedir un CDP
 */
export function useExpedirCDP() {
  const queryClient = useQueryClient()

  return useMutation({
    mutationFn: (id: number) => cdpService.expedirCDP(id),
    onSuccess: (data) => {
      // Invalidar listas para refrescar
      queryClient.invalidateQueries({ queryKey: cdpQueryKeys.lists() })
      queryClient.invalidateQueries({ queryKey: cdpQueryKeys.estadisticas({}) })
      
      toast.success(`CDP ${data.numero_cdp} expedido exitosamente`)
    },
    onError: (error: Error) => {
      toast.error(`Error al expedir CDP: ${error.message}`)
    },
  })
}

/**
 * Hook para anular un CDP
 */
export function useAnularCDP() {
  const queryClient = useQueryClient()

  return useMutation({
    mutationFn: ({ id, motivo }: { id: number; motivo: string }) =>
      cdpService.anularCDP(id, motivo),
    onSuccess: (data, variables) => {
      // Actualizar el cache del CDP específico
      queryClient.setQueryData(cdpQueryKeys.detail(variables.id), data)
      
      // Invalidar listas para refrescar
      queryClient.invalidateQueries({ queryKey: cdpQueryKeys.lists() })
      queryClient.invalidateQueries({ queryKey: cdpQueryKeys.estadisticas({}) })
      
      toast.success(`CDP ${data.numero_cdp} anulado exitosamente`)
    },
    onError: (error: Error) => {
      toast.error(`Error al anular CDP: ${error.message}`)
    },
  })
}

/**
 * Hook para duplicar un CDP
 */
export function useDuplicarCDP() {
  const queryClient = useQueryClient()

  return useMutation({
    mutationFn: (id: number) => cdpService.duplicarCDP(id),
    onSuccess: (data) => {
      // Invalidar lista de CDPs para mostrar el nuevo
      queryClient.invalidateQueries({ queryKey: cdpQueryKeys.lists() })
      queryClient.invalidateQueries({ queryKey: cdpQueryKeys.estadisticas({}) })
      
      toast.success(`CDP duplicado como ${data.numero_cdp}`)
    },
    onError: (error: Error) => {
      toast.error(`Error al duplicar CDP: ${error.message}`)
    },
  })
}

/**
 * Hook para exportar CDPs
 */
export function useExportarCDPs() {
  return useMutation({
    mutationFn: (filtros: ListarCDPsParams) => cdpService.exportarDisponibilidadesActivas(filtros),
    onSuccess: (blob: Blob) => {
      // Crear URL del blob y descargar
      const url = window.URL.createObjectURL(blob)
      const link = document.createElement('a')
      link.href = url
      link.download = `cdps_${getTodayISO()}.csv`
      document.body.appendChild(link)
      link.click()
      document.body.removeChild(link)
      window.URL.revokeObjectURL(url)
      
      toast.success('CDPs exportados exitosamente')
    },
    onError: (error: Error) => {
      toast.error(`Error al exportar CDPs: ${error.message}`)
    },
  })
}

/**
 * Hook para exportar Disponibilidades Activas (Elaboradas y Comprometidas)
 * Incluye: # disponibilidad, Fecha, Código Rubro, Nombre Rubro, Valor, Objeto
 */
export function useExportarDisponibilidadesActivas() {
  return useMutation({
    mutationFn: (filtros: ListarCDPsParams) => cdpService.exportarDisponibilidadesActivas(filtros),
    onSuccess: (blob: Blob) => {
      // Crear URL del blob y descargar
      const url = window.URL.createObjectURL(blob)
      const link = document.createElement('a')
      link.href = url
      link.download = `reporte_disponibilidades_activas_${getTodayISO()}.csv`
      document.body.appendChild(link)
      link.click()
      document.body.removeChild(link)
      window.URL.revokeObjectURL(url)
      
      toast.success('Reporte de Disponibilidades Activas exportado exitosamente')
    },
    onError: (error: Error) => {
      toast.error(`Error al exportar disponibilidades: ${error.message}`)
    },
  })
}
