/**
 * Hooks de React Query para el módulo de Registros Presupuestales (RP)
 */

import { useQuery, useMutation, useQueryClient, keepPreviousData } from '@tanstack/react-query'
import axios from 'axios'
import { toast } from 'sonner'
// RECONECTADO: Usando el servicio real para conectar con el backend
import rpService from '../services/rpService'
import type { CDPDisponible } from '../services/rpService'
import type { CrearRPData, FiltrosRP, ActualizarRPData, EstadisticasRP, RP } from '../types/rp.types'
import type { PaginatedResponse } from '@/types'
import { logger } from '@/utils/logger'

/** Extract detailed error message from axios or generic errors */
function getAxiosErrorDetail(error: unknown, fallback: string): string {
  if (axios.isAxiosError(error)) {
    const data = error.response?.data
    if (typeof data === 'string') return data
    if (data?.detail) return data.detail
    if (data?.message) return data.message
    if (Array.isArray(data?.non_field_errors)) return data.non_field_errors.join(', ')
    // Field-level errors
    if (data && typeof data === 'object') {
      const fieldErrors = Object.keys(data)
        .filter(key => Array.isArray(data[key]))
        .map(key => `${key}: ${data[key].join(', ')}`)
        .join('; ')
      if (fieldErrors) return fieldErrors
    }
  }
  if (error instanceof Error) return error.message
  return fallback
}

// Query Keys
const QUERY_KEYS = {
  RPS: 'rps',
  RP: 'rp',
  ESTADISTICAS: 'rp-estadisticas', 
  CDPS_DISPONIBLES: 'cdps-disponibles',
  DIFERENCIAS_PENDIENTES: 'diferencias-pendientes',
  CRONOGRAMA_PAGOS: 'cronograma-pagos',
  SIMULAR_LIBERACION: 'simular-liberacion'
} as const

/**
 * Hook para obtener lista paginada de RPs con filtros
 */
export const useRPs = (
  filtros?: FiltrosRP,
  page: number = 1,
  pageSize: number = 20
) => {
  const query = useQuery<PaginatedResponse<RP>>({
    queryKey: [QUERY_KEYS.RPS, filtros, page, pageSize],
    queryFn: async () => {
      const resultado = await rpService.obtenerRPs(filtros, page, pageSize)
      return resultado
    },
    staleTime: 5 * 60 * 1000, // 5 minutos
    refetchOnWindowFocus: false,
    retry: 2,
    enabled: true,
    refetchOnMount: true,
    // Mantener datos anteriores mientras se cargan nuevos (evita parpadeo de carga)
    placeholderData: keepPreviousData,
  })

  return query
}

/**
 * Hook para obtener un RP específico por ID
 */
export const useRP = (id: number) => {
  return useQuery<RP>({
    queryKey: [QUERY_KEYS.RP, id],
    queryFn: () => rpService.obtenerRP(id),
    enabled: !!id,
    staleTime: 5 * 60 * 1000,
    refetchOnWindowFocus: false
  })
}

/**
 * Hook para obtener estadísticas de RPs
 */
export const useEstadisticasRP = (vigencia?: number) => {
  return useQuery<EstadisticasRP>({
    queryKey: [QUERY_KEYS.ESTADISTICAS, vigencia],
    queryFn: async () => {
      const resultado = await rpService.obtenerEstadisticas(vigencia)
      return resultado
    },
    staleTime: 10 * 60 * 1000, // 10 minutos
    refetchOnWindowFocus: false
  })
}

/**
 * Hook para obtener CDPs disponibles
 */
export const useCDPsDisponibles = (vigencia?: number) => {
  return useQuery<CDPDisponible[]>({
    queryKey: [QUERY_KEYS.CDPS_DISPONIBLES, vigencia],
    // TODO: Fix queryFn - service returns { results: CDPDisponible[] } not CDPDisponible[]
    queryFn: async () => {
      const response = await rpService.obtenerCDPsDisponibles(vigencia)
      return response.results
    },
    staleTime: 5 * 60 * 1000,
    refetchOnWindowFocus: false,
    enabled: !!vigencia
  })
}

/**
 * Hook para crear un nuevo RP
 */
export const useCrearRP = () => {
  const queryClient = useQueryClient()

  return useMutation({
    mutationFn: (data: CrearRPData) => rpService.crearRP(data),
    onSuccess: (nuevoRP) => {
      // Invalidar las queries relacionadas
      queryClient.invalidateQueries({ queryKey: [QUERY_KEYS.RPS] })
      queryClient.invalidateQueries({ queryKey: [QUERY_KEYS.ESTADISTICAS] })
      queryClient.invalidateQueries({ queryKey: [QUERY_KEYS.CDPS_DISPONIBLES] })
      
      toast.success('RP creado exitosamente', {
        description: `RP #${nuevoRP.numero_rp} ha sido creado`
      })
    },
    onError: (error: unknown) => {
      logger.error('Error creando RP:', error)

      if (axios.isAxiosError(error)) {
        logger.error('Error details:', {
          status: error.response?.status,
          statusText: error.response?.statusText,
          data: error.response?.data,
        })
      }

      toast.error('Error al crear RP', {
        description: getAxiosErrorDetail(error, 'Ocurrió un error inesperado')
      })
    }
  })
}

/**
 * Hook para actualizar un RP existente
 */
export const useActualizarRP = () => {
  const queryClient = useQueryClient()

  return useMutation({
    mutationFn: ({ id, data }: { id: number, data: ActualizarRPData }) => 
      rpService.actualizarRP(id, data),
    onSuccess: (rpActualizado) => {
      // Actualizar la cache del RP específico
      queryClient.setQueryData([QUERY_KEYS.RP, rpActualizado.id], rpActualizado)
      
      // Invalidar listas y estadísticas
      queryClient.invalidateQueries({ queryKey: [QUERY_KEYS.RPS] })
      queryClient.invalidateQueries({ queryKey: [QUERY_KEYS.ESTADISTICAS] })
      
      toast.success('RP actualizado exitosamente', {
        description: `RP #${rpActualizado.numero_rp} ha sido actualizado`
      })
    },
    onError: (error: unknown) => {
      logger.error('Error actualizando RP:', error)
      toast.error('Error al actualizar RP', {
        description: getAxiosErrorDetail(error, 'Ocurrió un error inesperado')
      })
    }
  })
}

/**
 * Hook para expedir un RP (pasar de BORRADOR a EXPEDIDO)
 */
export const useExpedirRP = () => {
  const queryClient = useQueryClient()

  return useMutation({
    mutationFn: (id: number) => rpService.expedirRP(id),
    onSuccess: (rpExpedido) => {
      // Actualizar la cache del RP específico
      queryClient.setQueryData([QUERY_KEYS.RP, rpExpedido.id], rpExpedido)
      
      // Invalidar listas y estadísticas
      queryClient.invalidateQueries({ queryKey: [QUERY_KEYS.RPS] })
      queryClient.invalidateQueries({ queryKey: [QUERY_KEYS.ESTADISTICAS] })
      
      toast.success('RP expedido exitosamente', {
        description: `RP #${rpExpedido.numero_rp} ha sido expedido`
      })
    },
    onError: (error: unknown) => {
      logger.error('Error expidiendo RP:', error)
      toast.error('Error al expedir RP', {
        description: getAxiosErrorDetail(error, 'No se pudo expedir el RP')
      })
    }
  })
}

/**
 * Hook para anular un RP
 */
export const useAnularRP = () => {
  const queryClient = useQueryClient()

  return useMutation({
    mutationFn: ({ id, motivo }: { id: number, motivo: string }) => 
      rpService.anularRP(id, motivo),
    onSuccess: (rpAnulado) => {
      // Actualizar la cache del RP específico
      queryClient.setQueryData([QUERY_KEYS.RP, rpAnulado.id], rpAnulado)
      
      // Invalidar listas y estadísticas
      queryClient.invalidateQueries({ queryKey: [QUERY_KEYS.RPS] })
      queryClient.invalidateQueries({ queryKey: [QUERY_KEYS.ESTADISTICAS] })
      
      toast.success('RP anulado exitosamente', {
        description: `RP #${rpAnulado.numero_rp} ha sido anulado`
      })
    },
    onError: (error: unknown) => {
      logger.error('Error anulando RP:', error)
      toast.error('Error al anular RP', {
        description: getAxiosErrorDetail(error, 'No se pudo anular el RP')
      })
    }
  })
}

/**
 * Hook para eliminar un RP
 */
export const useEliminarRP = () => {
  const queryClient = useQueryClient()

  return useMutation({
    mutationFn: (id: number) => rpService.eliminarRP(id),
    onSuccess: (_, id) => {
      // Remover de la cache
      queryClient.removeQueries({ queryKey: [QUERY_KEYS.RP, id] })
      
      // Invalidar listas y estadísticas
      queryClient.invalidateQueries({ queryKey: [QUERY_KEYS.RPS] })
      queryClient.invalidateQueries({ queryKey: [QUERY_KEYS.ESTADISTICAS] })
      
      toast.success('RP eliminado exitosamente')
    },
    onError: (error: unknown) => {
      logger.error('Error eliminando RP:', error)
      toast.error('Error al eliminar RP', {
        description: getAxiosErrorDetail(error, 'No se pudo eliminar el RP')
      })
    }
  })
}

/**
 * Hook para obtener cronograma de pagos de un RP
 */
export const useCronogramaPagos = (rpId: number) => {
  return useQuery({
    queryKey: [QUERY_KEYS.CRONOGRAMA_PAGOS, rpId],
    queryFn: () => rpService.obtenerCronogramaPagos(rpId),
    enabled: !!rpId,
    staleTime: 5 * 60 * 1000
  })
}

/**
 * Hook para simular liberación de diferencias
 */
export const useSimularLiberacion = (id: number) => {
  return useQuery({
    queryKey: [QUERY_KEYS.SIMULAR_LIBERACION, id],
    queryFn: () => rpService.simularLiberacion(id),
    enabled: false, // No ejecutar automáticamente
    staleTime: 0, // Siempre refrescar
    refetchOnWindowFocus: false
  })
}

/**
 * Hook para liberar diferencias de un RP
 */
export const useLiberarDiferencias = () => {
  const queryClient = useQueryClient()

  return useMutation({
    mutationFn: (id: number) => rpService.liberarDiferencias(id),
    onSuccess: (_, id) => {
      // Invalidar queries relacionadas
      queryClient.invalidateQueries({ queryKey: [QUERY_KEYS.RP, id] })
      queryClient.invalidateQueries({ queryKey: [QUERY_KEYS.RPS] })
      queryClient.invalidateQueries({ queryKey: [QUERY_KEYS.DIFERENCIAS_PENDIENTES] })
      queryClient.invalidateQueries({ queryKey: [QUERY_KEYS.CDPS_DISPONIBLES] })
      
      toast.success('Diferencias liberadas exitosamente')
    },
    onError: (error: unknown) => {
      logger.error('Error liberando diferencias:', error)
      toast.error('Error al liberar diferencias', {
        description: getAxiosErrorDetail(error, 'No se pudieron liberar las diferencias')
      })
    }
  })
}

/**
 * Hook para obtener diferencias pendientes de liberación
 */
export const useDiferenciasPendientes = () => {
  return useQuery({
    queryKey: [QUERY_KEYS.DIFERENCIAS_PENDIENTES],
    queryFn: () => rpService.obtenerDiferenciasPendientes(),
    staleTime: 5 * 60 * 1000
  })
}

/**
 * Hook para liberar diferencias de múltiples RPs
 */
export const useLiberarDiferenciasMasivo = () => {
  const queryClient = useQueryClient()

  return useMutation({
    mutationFn: (rpIds: number[]) => rpService.liberarDiferenciasMasivo(rpIds),
    onSuccess: (resultado: unknown) => {
      // Invalidar todas las queries relacionadas
      queryClient.invalidateQueries({ queryKey: [QUERY_KEYS.RPS] })
      queryClient.invalidateQueries({ queryKey: [QUERY_KEYS.DIFERENCIAS_PENDIENTES] })
      queryClient.invalidateQueries({ queryKey: [QUERY_KEYS.CDPS_DISPONIBLES] })
      queryClient.invalidateQueries({ queryKey: [QUERY_KEYS.ESTADISTICAS] })

      const result = resultado as { exitosos?: number; procesados?: number; errores?: Array<{ id?: number; error?: string }> }
      toast.success('Liberación masiva completada', {
        description: `${result?.exitosos || 0} de ${result?.procesados || 0} RPs procesados exitosamente`
      })

      // Mostrar errores si los hay
      if (result?.errores && result.errores.length > 0) {
        result.errores.forEach((err) => {
          toast.error(`Error RP #${err?.id}`, {
            description: err?.error
          })
        })
      }
    },
    onError: (error: unknown) => {
      logger.error('Error en liberación masiva:', error)
      toast.error('Error en liberación masiva', {
        description: getAxiosErrorDetail(error, 'No se pudieron procesar todos los RPs')
      })
    }
  })
}

/**
 * Hook para generar obligación desde cronograma
 */
export const useGenerarObligacion = () => {
  const queryClient = useQueryClient()

  return useMutation({
    mutationFn: (cuotaId: number) => rpService.generarObligacionDesdeCuota(cuotaId),
    onSuccess: () => {
      // Invalidar cronogramas y estadísticas
      queryClient.invalidateQueries({ queryKey: [QUERY_KEYS.CRONOGRAMA_PAGOS] })
      queryClient.invalidateQueries({ queryKey: [QUERY_KEYS.ESTADISTICAS] })
      
      toast.success('Obligación presupuestal generada exitosamente')
    },
    onError: (error: unknown) => {
      logger.error('Error generando obligación:', error)
      toast.error('Error al generar obligación', {
        description: getAxiosErrorDetail(error, 'No se pudo generar la obligación')
      })
    }
  })
}


