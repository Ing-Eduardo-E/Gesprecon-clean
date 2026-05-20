/**
 * Hooks de React Query para operaciones de Beneficiarios
 * Maneja el estado del servidor y cache para los beneficiarios
 */

import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import axios from 'axios'
import { toast } from 'sonner'
import { beneficiariosService } from '../services/beneficiariosService'
import { logger } from '@/utils/logger'
import type {
  BeneficiarioCreate,
  BeneficiarioUpdate,
  FiltrosBeneficiarios
} from '../types/beneficiarios.types'

// ============================================================================
// QUERY KEYS
// ============================================================================

export const beneficiariosQueryKeys = {
  all: ['beneficiarios'] as const,
  lists: () => [...beneficiariosQueryKeys.all, 'list'] as const,
  list: (filtros: FiltrosBeneficiarios) => [...beneficiariosQueryKeys.lists(), filtros] as const,
  activos: () => [...beneficiariosQueryKeys.all, 'activos'] as const,
  responsables: () => [...beneficiariosQueryKeys.all, 'responsables'] as const,
  details: () => [...beneficiariosQueryKeys.all, 'detail'] as const,
  detail: (id: number) => [...beneficiariosQueryKeys.details(), id] as const,
}

// ============================================================================
// QUERIES (useQuery)
// ============================================================================

/**
 * Hook para listar beneficiarios con filtros opcionales
 */
export function useListarBeneficiarios(filtros: FiltrosBeneficiarios = {}) {
  return useQuery({
    queryKey: beneficiariosQueryKeys.list(filtros),
    queryFn: () => beneficiariosService.listar(filtros),
    staleTime: 5 * 60 * 1000, // 5 minutos
    refetchOnWindowFocus: false,
    placeholderData: (previousData) => previousData,
  })
}

/**
 * Hook para listar solo beneficiarios activos
 */
export function useListarBeneficiariosActivos() {
  return useQuery({
    queryKey: beneficiariosQueryKeys.activos(),
    queryFn: () => beneficiariosService.listarActivos(),
    staleTime: 5 * 60 * 1000,
    refetchOnWindowFocus: false,
  })
}

/**
 * Hook para listar beneficiarios que pueden ser responsables
 * (EMPLEADO activos)
 */
export function useListarResponsables() {
  return useQuery({
    queryKey: beneficiariosQueryKeys.responsables(),
    queryFn: () => beneficiariosService.listarResponsables(),
    staleTime: 5 * 60 * 1000,
    refetchOnWindowFocus: false,
  })
}

/**
 * Hook para obtener detalles de un beneficiario específico
 */
export function useObtenerBeneficiario(id: number, enabled: boolean = true) {
  return useQuery({
    queryKey: beneficiariosQueryKeys.detail(id),
    queryFn: () => beneficiariosService.obtenerDetalle(id),
    enabled: enabled && !!id && id > 0,
    staleTime: 5 * 60 * 1000,
    refetchOnWindowFocus: false,
  })
}

// ============================================================================
// MUTATIONS (useMutation)
// ============================================================================

/**
 * Hook para crear un nuevo beneficiario
 */
export function useCrearBeneficiario() {
  const queryClient = useQueryClient()

  return useMutation({
    mutationFn: (data: BeneficiarioCreate) => beneficiariosService.crear(data),
    onSuccess: (data) => {
      // Invalidar queries para refrescar listas
      setTimeout(() => {
        queryClient.invalidateQueries({ queryKey: beneficiariosQueryKeys.lists() })
        queryClient.invalidateQueries({ queryKey: beneficiariosQueryKeys.activos() })
        queryClient.invalidateQueries({ queryKey: beneficiariosQueryKeys.responsables() })
      }, 100)

      toast.success('Beneficiario creado exitosamente', {
        description: `${data.numero_identificacion} - ${data.nombre_completo || 'Sin nombre'}`
      })
    },
    onError: (error: unknown) => {
      logger.error('❌ Error al crear beneficiario:', error)

      const mensaje = axios.isAxiosError(error)
        ? error.response?.data?.error || error.response?.data?.message || error.message
        : error instanceof Error ? error.message : 'Error al crear beneficiario'

      toast.error('Error al crear beneficiario', {
        description: mensaje
      })
    },
  })
}

/**
 * Hook para actualizar un beneficiario existente (PUT completo)
 */
export function useActualizarBeneficiario() {
  const queryClient = useQueryClient()

  return useMutation({
    mutationFn: ({ id, data }: { id: number; data: BeneficiarioUpdate }) =>
      beneficiariosService.actualizar(id, data),
    onSuccess: (data, variables) => {


      // Actualizar el cache del beneficiario específico
      queryClient.setQueryData(beneficiariosQueryKeys.detail(variables.id), data)

      // Invalidar listas
      queryClient.invalidateQueries({ queryKey: beneficiariosQueryKeys.lists() })
      queryClient.invalidateQueries({ queryKey: beneficiariosQueryKeys.activos() })
      queryClient.invalidateQueries({ queryKey: beneficiariosQueryKeys.responsables() })

      toast.success('Beneficiario actualizado exitosamente', {
        description: `${data.numero_identificacion} - ${data.nombre_completo || 'Sin nombre'}`
      })
    },
    onError: (error: unknown) => {
      logger.error('❌ Error al actualizar beneficiario:', error)

      const mensaje = axios.isAxiosError(error)
        ? error.response?.data?.error || error.response?.data?.message || error.message
        : error instanceof Error ? error.message : 'Error al actualizar beneficiario'

      toast.error('Error al actualizar beneficiario', {
        description: mensaje
      })
    },
  })
}

/**
 * Hook para actualización parcial de un beneficiario (PATCH)
 */
export function useActualizarParcialBeneficiario() {
  const queryClient = useQueryClient()

  return useMutation({
    mutationFn: ({ id, data }: { id: number; data: Partial<BeneficiarioUpdate> }) =>
      beneficiariosService.actualizarParcial(id, data),
    onSuccess: (data, variables) => {


      queryClient.setQueryData(beneficiariosQueryKeys.detail(variables.id), data)
      queryClient.invalidateQueries({ queryKey: beneficiariosQueryKeys.lists() })
      queryClient.invalidateQueries({ queryKey: beneficiariosQueryKeys.activos() })
      queryClient.invalidateQueries({ queryKey: beneficiariosQueryKeys.responsables() })

      toast.success('Beneficiario actualizado')
    },
    onError: (error: unknown) => {
      logger.error('❌ Error al actualizar beneficiario:', error)
      toast.error('Error al actualizar beneficiario')
    },
  })
}

/**
 * Hook para eliminar un beneficiario
 */
export function useEliminarBeneficiario() {
  const queryClient = useQueryClient()

  return useMutation({
    mutationFn: (id: number) => beneficiariosService.eliminar(id),
    onSuccess: (_, id) => {


      // Remover del cache
      queryClient.removeQueries({ queryKey: beneficiariosQueryKeys.detail(id) })

      // Invalidar listas
      queryClient.invalidateQueries({ queryKey: beneficiariosQueryKeys.lists() })
      queryClient.invalidateQueries({ queryKey: beneficiariosQueryKeys.activos() })
      queryClient.invalidateQueries({ queryKey: beneficiariosQueryKeys.responsables() })

      toast.success('Beneficiario eliminado exitosamente')
    },
    onError: (error: unknown) => {
      logger.error('❌ Error al eliminar beneficiario:', error)

      const mensaje = axios.isAxiosError(error)
        ? error.response?.data?.error || error.response?.data?.message || error.message
        : error instanceof Error ? error.message : 'Error al eliminar beneficiario'

      toast.error('Error al eliminar beneficiario', {
        description: mensaje
      })
    },
  })
}

/**
 * Hook para activar un beneficiario inactivo
 */
export function useActivarBeneficiario() {
  const queryClient = useQueryClient()

  return useMutation({
    mutationFn: (id: number) => beneficiariosService.activar(id),
    onSuccess: (data, id) => {


      queryClient.setQueryData(beneficiariosQueryKeys.detail(id), data)
      queryClient.invalidateQueries({ queryKey: beneficiariosQueryKeys.lists() })
      queryClient.invalidateQueries({ queryKey: beneficiariosQueryKeys.activos() })
      queryClient.invalidateQueries({ queryKey: beneficiariosQueryKeys.responsables() })

      toast.success('Beneficiario activado exitosamente', {
        description: data.nombre_completo || data.numero_identificacion
      })
    },
    onError: (error: unknown) => {
      logger.error('❌ Error al activar beneficiario:', error)
      toast.error('Error al activar beneficiario')
    },
  })
}

/**
 * Hook para inactivar un beneficiario
 */
export function useInactivarBeneficiario() {
  const queryClient = useQueryClient()

  return useMutation({
    mutationFn: (id: number) => beneficiariosService.inactivar(id),
    onSuccess: (data, id) => {


      queryClient.setQueryData(beneficiariosQueryKeys.detail(id), data)
      queryClient.invalidateQueries({ queryKey: beneficiariosQueryKeys.lists() })
      queryClient.invalidateQueries({ queryKey: beneficiariosQueryKeys.activos() })
      queryClient.invalidateQueries({ queryKey: beneficiariosQueryKeys.responsables() })

      toast.success('Beneficiario inactivado exitosamente', {
        description: data.nombre_completo || data.numero_identificacion
      })
    },
    onError: (error: unknown) => {
      logger.error('❌ Error al inactivar beneficiario:', error)
      toast.error('Error al inactivar beneficiario')
    },
  })
}


