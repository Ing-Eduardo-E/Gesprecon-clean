/**
 * Hook principal para gestión de Obligaciones Presupuestales
 * Migrado a TanStack Query
 */
import { useState, useCallback } from 'react'
import { useQuery, useQueryClient } from '@tanstack/react-query'
import { toast } from 'sonner'
import { opService } from '../services/op.service'
import type {
  ObligacionPresupuestal,
  FiltrosOP,
  ResumenOP
} from '../types/op.types'

export const opQueryKeys = {
  all: ['presupuestal', 'ops'] as const,
  lists: () => [...opQueryKeys.all, 'list'] as const,
  list: (filtros: Record<string, unknown>) => [...opQueryKeys.lists(), filtros] as const,
  resumen: (vigencia: number) => [...opQueryKeys.all, 'resumen', vigencia] as const,
}

export interface UseOPsReturn {
  // Estado
  ops: ObligacionPresupuestal[]
  loading: boolean
  error: string | null

  // Paginación
  totalOps: number
  currentPage: number
  totalPages: number
  pageSize: number

  // Resumen
  resumen: ResumenOP | null

  // Acciones
  cargarOPs: (filtros?: FiltrosOP) => Promise<void>
  refrescar: () => Promise<void>
  cambiarPagina: (page: number) => void
  cambiarTamañoPagina: (size: number) => void
}

export const useOPs = (vigencia: number, filtrosIniciales: FiltrosOP = {}) => {
  const queryClient = useQueryClient()

  // Paginación local state (drives query key)
  const [currentPage, setCurrentPage] = useState(1)
  const [pageSize, setPageSize] = useState(10)
  const [filtros, setFiltros] = useState<FiltrosOP>({
    ...filtrosIniciales,
    vigencia,
    page: 1,
    page_size: 10
  })

  const filtrosCompletos = {
    ...filtros,
    vigencia,
    page: currentPage,
    page_size: pageSize
  }

  // Query para lista de OPs
  const opsQuery = useQuery({
    queryKey: opQueryKeys.list(filtrosCompletos),
    queryFn: () => opService.listar(filtrosCompletos),
    staleTime: 5 * 60 * 1000,
    refetchOnWindowFocus: false,
  })

  // Query para resumen
  const resumenQuery = useQuery({
    queryKey: opQueryKeys.resumen(vigencia),
    queryFn: () => opService.obtenerResumen(vigencia),
    staleTime: 5 * 60 * 1000,
    refetchOnWindowFocus: false,
  })

  const totalOps = opsQuery.data?.count ?? 0
  const totalPages = Math.ceil(totalOps / pageSize)

  /**
   * Cargar OPs con nuevos filtros
   */
  const cargarOPs = useCallback(async (nuevosFiltros?: FiltrosOP) => {
    if (nuevosFiltros) {
      setFiltros(prev => ({ ...prev, ...nuevosFiltros }))
      if (nuevosFiltros.page) setCurrentPage(nuevosFiltros.page)
      if (nuevosFiltros.page_size) setPageSize(nuevosFiltros.page_size)
    }
    // TanStack Query will refetch automatically when key changes
    // but also allow manual invalidation
    await queryClient.invalidateQueries({ queryKey: opQueryKeys.lists() })
  }, [queryClient])

  /**
   * Refrescar lista y resumen
   */
  const refrescar = useCallback(async () => {
    await Promise.all([
      queryClient.invalidateQueries({ queryKey: opQueryKeys.lists() }),
      queryClient.invalidateQueries({ queryKey: opQueryKeys.resumen(vigencia) })
    ])
  }, [queryClient, vigencia])

  /**
   * Cambiar página
   */
  const cambiarPagina = useCallback((page: number) => {
    setCurrentPage(page)
  }, [])

  /**
   * Cambiar tamaño de página
   */
  const cambiarTamañoPagina = useCallback((size: number) => {
    setPageSize(size)
    setCurrentPage(1)
  }, [])

  // Show toast on error
  if (opsQuery.error) {
    const errorMsg = opsQuery.error instanceof Error
      ? opsQuery.error.message
      : 'Error al cargar obligaciones presupuestales'
    // Only toast once per error via query's built-in deduplication
    if (!opsQuery.isFetching) {
      toast.error('Error', { description: errorMsg, id: 'ops-error' })
    }
  }

  return {
    // Estado
    ops: opsQuery.data?.results ?? [],
    loading: opsQuery.isLoading,
    error: opsQuery.error ? (opsQuery.error instanceof Error ? opsQuery.error.message : 'Error al cargar obligaciones presupuestales') : null,

    // Paginación
    totalOps,
    currentPage,
    totalPages,
    pageSize,

    // Resumen
    resumen: resumenQuery.data ?? null,

    // Acciones
    cargarOPs,
    refrescar,
    cambiarPagina,
    cambiarTamañoPagina
  }
}

export default useOPs
