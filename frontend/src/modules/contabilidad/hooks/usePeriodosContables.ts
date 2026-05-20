/**
 * Hook personalizado para gestión de Períodos Contables
 * Migrado a TanStack Query
 */

import { useState, useCallback } from 'react'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'

import PeriodoContableService from '../services/periodo-contable.service'
import type {
  PeriodoContable,
  FiltrosPeriodosContables,
  MetricasPeriodosContables,
  FormularioPeriodoContable
} from '../types/periodo-contable.types'

// ============================================================================
// QUERY KEYS
// ============================================================================

export const periodosContablesQueryKeys = {
  all: ['contabilidad', 'periodos-contables'] as const,
  lists: () => [...periodosContablesQueryKeys.all, 'list'] as const,
  list: (filtros: FiltrosPeriodosContables) => [...periodosContablesQueryKeys.lists(), filtros] as const,
}

// ============================================================================
// HOOK PRINCIPAL
// ============================================================================

interface UsePeriodosContablesReturn {
  periodos: PeriodoContable[]
  loading: boolean
  error: string | null
  metricas: MetricasPeriodosContables | null
  filtros: FiltrosPeriodosContables
  totalItems: number
  currentPage: number
  totalPages: number

  // Acciones
  obtenerPeriodos: () => Promise<void>
  crearPeriodo: (datos: FormularioPeriodoContable) => Promise<void>
  cerrarPeriodo: (id: string, notas?: string) => Promise<void>
  cambiarPagina: (page: number) => void
  actualizarFiltros: (filtros: Partial<FiltrosPeriodosContables>) => void
  refrescarDatos: () => Promise<void>
}

export const usePeriodosContables = (
  filtrosIniciales?: FiltrosPeriodosContables
): UsePeriodosContablesReturn => {
  const queryClient = useQueryClient()
  const [filtros, setFiltros] = useState<FiltrosPeriodosContables>(
    filtrosIniciales || { page: 1, page_size: 20 }
  )

  // Query principal: listar períodos
  const periodosQuery = useQuery({
    queryKey: periodosContablesQueryKeys.list(filtros),
    queryFn: () => PeriodoContableService.obtenerPeriodos(filtros),
    staleTime: 5 * 60 * 1000,
    refetchOnWindowFocus: false,
  })

  // Mutation: crear período
  const crearMutation = useMutation({
    mutationFn: (datos: FormularioPeriodoContable) => PeriodoContableService.crearPeriodo(datos),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: periodosContablesQueryKeys.lists() })
    },
  })

  // Mutation: cerrar período
  const cerrarMutation = useMutation({
    mutationFn: ({ id, notas }: { id: string; notas?: string }) =>
      PeriodoContableService.cerrarPeriodo(id, notas),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: periodosContablesQueryKeys.lists() })
    },
  })

  // Derivar datos
  const responseData = periodosQuery.data
  const periodos = responseData?.success ? responseData.data.results : []
  const totalItems = responseData?.success ? responseData.data.count : 0
  const currentPage = filtros.page || 1
  const totalPages = Math.ceil(totalItems / (filtros.page_size || 20))

  // Derivar error
  const queryError = periodosQuery.error
    ? (periodosQuery.error instanceof Error ? periodosQuery.error.message : 'Error al obtener períodos')
    : responseData && !responseData.success
      ? (responseData.message || 'Error al obtener períodos')
      : crearMutation.error
        ? (crearMutation.error instanceof Error ? crearMutation.error.message : 'Error al crear período')
        : cerrarMutation.error
          ? (cerrarMutation.error instanceof Error ? cerrarMutation.error.message : 'Error al cerrar período')
          : null

  // Acciones
  const obtenerPeriodos = useCallback(async () => {
    queryClient.invalidateQueries({ queryKey: periodosContablesQueryKeys.lists() })
  }, [queryClient])

  const crearPeriodo = useCallback(async (datos: FormularioPeriodoContable) => {
    const response = await crearMutation.mutateAsync(datos)
    if (!response.success) {
      throw new Error(response.message || 'Error al crear período')
    }
  }, [crearMutation])

  const cerrarPeriodo = useCallback(async (id: string, notas?: string) => {
    const response = await cerrarMutation.mutateAsync({ id, notas })
    if (!response.success) {
      throw new Error(response.message || 'Error al cerrar período')
    }
  }, [cerrarMutation])

  const cambiarPagina = useCallback((page: number) => {
    setFiltros(prev => ({ ...prev, page }))
  }, [])

  const actualizarFiltros = useCallback((nuevosFiltros: Partial<FiltrosPeriodosContables>) => {
    setFiltros(prev => ({ ...prev, ...nuevosFiltros, page: 1 }))
  }, [])

  const refrescarDatos = useCallback(async () => {
    queryClient.invalidateQueries({ queryKey: periodosContablesQueryKeys.lists() })
  }, [queryClient])

  const loading = periodosQuery.isLoading || crearMutation.isPending || cerrarMutation.isPending

  return {
    periodos,
    loading,
    error: queryError,
    metricas: null,
    filtros,
    totalItems,
    currentPage,
    totalPages,

    // Acciones
    obtenerPeriodos,
    crearPeriodo,
    cerrarPeriodo,
    cambiarPagina,
    actualizarFiltros,
    refrescarDatos
  }
}

export default usePeriodosContables
