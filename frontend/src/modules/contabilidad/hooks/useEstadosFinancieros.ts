/**
 * Hook personalizado para gestión de Estados Financieros
 * Migrado a TanStack Query
 */

import { useState, useCallback } from 'react'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'

import EstadosFinancierosService from '../services/estados-financieros.service'
import type {
  EstadoFinanciero,
  FiltrosEstadosFinancieros,
  FormularioEstadoFinanciero
} from '../types/estados-financieros.types'

// ============================================================================
// QUERY KEYS
// ============================================================================

export const estadosFinancierosQueryKeys = {
  all: ['contabilidad', 'estados-financieros'] as const,
  lists: () => [...estadosFinancierosQueryKeys.all, 'list'] as const,
  list: (filtros: FiltrosEstadosFinancieros) => [...estadosFinancierosQueryKeys.lists(), filtros] as const,
}

// ============================================================================
// HOOK PRINCIPAL
// ============================================================================

interface UseEstadosFinancierosReturn {
  estados: EstadoFinanciero[]
  loading: boolean
  error: string | null
  filtros: FiltrosEstadosFinancieros
  totalItems: number
  currentPage: number
  totalPages: number

  // Acciones
  obtenerEstados: () => Promise<void>
  generarEstadoFinanciero: (datos: FormularioEstadoFinanciero) => Promise<void>
  cambiarPagina: (page: number) => void
  actualizarFiltros: (filtros: Partial<FiltrosEstadosFinancieros>) => void
  refrescarDatos: () => Promise<void>
}

export const useEstadosFinancieros = (
  filtrosIniciales?: FiltrosEstadosFinancieros
): UseEstadosFinancierosReturn => {
  const queryClient = useQueryClient()
  const [filtros, setFiltros] = useState<FiltrosEstadosFinancieros>(
    filtrosIniciales || { page: 1, page_size: 20 }
  )

  // Query principal: listar estados financieros
  const estadosQuery = useQuery({
    queryKey: estadosFinancierosQueryKeys.list(filtros),
    queryFn: () => EstadosFinancierosService.obtenerEstadosFinancieros(filtros),
    staleTime: 5 * 60 * 1000,
    refetchOnWindowFocus: false,
  })

  // Mutation: generar estado financiero
  const generarMutation = useMutation({
    mutationFn: (datos: FormularioEstadoFinanciero) =>
      EstadosFinancierosService.generarEstadoFinanciero(datos),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: estadosFinancierosQueryKeys.lists() })
    },
  })

  // Derivar datos
  const responseData = estadosQuery.data
  const estados = responseData?.success ? responseData.data.results : []
  const totalItems = responseData?.success ? responseData.data.count : 0
  const currentPage = filtros.page || 1
  const totalPages = Math.ceil(totalItems / (filtros.page_size || 20))

  // Derivar error
  const queryError = estadosQuery.error
    ? (estadosQuery.error instanceof Error ? estadosQuery.error.message : 'Error al obtener estados financieros')
    : responseData && !responseData.success
      ? (responseData.message || 'Error al obtener estados financieros')
      : generarMutation.error
        ? (generarMutation.error instanceof Error ? generarMutation.error.message : 'Error al generar estado financiero')
        : null

  // Acciones
  const obtenerEstados = useCallback(async () => {
    queryClient.invalidateQueries({ queryKey: estadosFinancierosQueryKeys.lists() })
  }, [queryClient])

  const generarEstadoFinanciero = useCallback(async (datos: FormularioEstadoFinanciero) => {
    const response = await generarMutation.mutateAsync(datos)
    if (!response.success) {
      throw new Error(response.message || 'Error al generar estado financiero')
    }
  }, [generarMutation])

  const cambiarPagina = useCallback((page: number) => {
    setFiltros(prev => ({ ...prev, page }))
  }, [])

  const actualizarFiltros = useCallback((nuevosFiltros: Partial<FiltrosEstadosFinancieros>) => {
    setFiltros(prev => ({ ...prev, ...nuevosFiltros, page: 1 }))
  }, [])

  const refrescarDatos = useCallback(async () => {
    queryClient.invalidateQueries({ queryKey: estadosFinancierosQueryKeys.lists() })
  }, [queryClient])

  const loading = estadosQuery.isLoading || generarMutation.isPending

  return {
    estados,
    loading,
    error: queryError,
    filtros,
    totalItems,
    currentPage,
    totalPages,

    // Acciones
    obtenerEstados,
    generarEstadoFinanciero,
    cambiarPagina,
    actualizarFiltros,
    refrescarDatos
  }
}

export default useEstadosFinancieros
