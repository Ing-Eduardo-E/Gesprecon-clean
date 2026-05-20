/**
 * Hook personalizado para gestión de Libro Mayor
 * Migrado a TanStack Query
 */

import { useState, useCallback } from 'react'
import { useQuery, useQueryClient } from '@tanstack/react-query'

import LibroMayorService from '../services/libro-mayor.service'
import type {
  LibroMayor,
  FiltrosLibroMayor,
  MetricasLibroMayor
} from '../types/libro-mayor.types'

// ============================================================================
// QUERY KEYS
// ============================================================================

export const libroMayorQueryKeys = {
  all: ['contabilidad', 'libro-mayor'] as const,
  lists: () => [...libroMayorQueryKeys.all, 'list'] as const,
  list: (filtros: FiltrosLibroMayor) => [...libroMayorQueryKeys.lists(), filtros] as const,
  metricas: () => [...libroMayorQueryKeys.all, 'metricas'] as const,
}

// ============================================================================
// HOOK PRINCIPAL
// ============================================================================

interface UseLibroMayorReturn {
  registros: LibroMayor[]
  loading: boolean
  error: string | null
  metricas: MetricasLibroMayor | null
  filtros: FiltrosLibroMayor
  totalItems: number
  currentPage: number
  totalPages: number

  // Acciones
  obtenerRegistros: () => Promise<void>
  cambiarPagina: (page: number) => void
  actualizarFiltros: (filtros: Partial<FiltrosLibroMayor>) => void
  refrescarDatos: () => Promise<void>
}

export const useLibroMayor = (
  filtrosIniciales?: FiltrosLibroMayor
): UseLibroMayorReturn => {
  const queryClient = useQueryClient()
  const [filtros, setFiltros] = useState<FiltrosLibroMayor>(
    filtrosIniciales || { page: 1, page_size: 20 }
  )

  // Query principal: listar registros
  const registrosQuery = useQuery({
    queryKey: libroMayorQueryKeys.list(filtros),
    queryFn: () => LibroMayorService.obtenerRegistros(filtros),
    staleTime: 5 * 60 * 1000,
    refetchOnWindowFocus: false,
  })

  // Query de métricas
  const metricasQuery = useQuery({
    queryKey: libroMayorQueryKeys.metricas(),
    queryFn: () => LibroMayorService.obtenerMetricas(),
    staleTime: 5 * 60 * 1000,
    refetchOnWindowFocus: false,
  })

  // Derivar datos
  const responseData = registrosQuery.data
  const registros = responseData?.success ? responseData.data.results : []
  const totalItems = responseData?.success ? responseData.data.count : 0
  const currentPage = filtros.page || 1
  const totalPages = Math.ceil(totalItems / (filtros.page_size || 20))
  const metricas = metricasQuery.data?.success ? metricasQuery.data.data : null

  // Derivar error
  const queryError = registrosQuery.error
    ? (registrosQuery.error instanceof Error ? registrosQuery.error.message : 'Error al obtener registros')
    : responseData && !responseData.success
      ? (responseData.message || 'Error al obtener registros')
      : null

  // Acciones
  const obtenerRegistros = useCallback(async () => {
    queryClient.invalidateQueries({ queryKey: libroMayorQueryKeys.lists() })
  }, [queryClient])

  const cambiarPagina = useCallback((page: number) => {
    setFiltros(prev => ({ ...prev, page }))
  }, [])

  const actualizarFiltros = useCallback((nuevosFiltros: Partial<FiltrosLibroMayor>) => {
    setFiltros(prev => ({ ...prev, ...nuevosFiltros, page: 1 }))
  }, [])

  const refrescarDatos = useCallback(async () => {
    queryClient.invalidateQueries({ queryKey: libroMayorQueryKeys.lists() })
    queryClient.invalidateQueries({ queryKey: libroMayorQueryKeys.metricas() })
  }, [queryClient])

  return {
    registros,
    loading: registrosQuery.isLoading,
    error: queryError,
    metricas,
    filtros,
    totalItems,
    currentPage,
    totalPages,

    // Acciones
    obtenerRegistros,
    cambiarPagina,
    actualizarFiltros,
    refrescarDatos
  }
}

export default useLibroMayor
