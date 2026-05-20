/**
 * Hook useSuperAdminEmpresas
 * Sistema GESPRECON - Migrado a TanStack Query
 *
 * Hook para gestionar listado de empresas en SuperAdmin
 */

import { useState, useCallback, useEffect, useRef } from 'react'
import { useQuery, useQueryClient } from '@tanstack/react-query'
import { superAdminEmpresaService } from '../services/superadminEmpresa.service'
import type {
  EmpresaConEstadisticas,
  EmpresasFiltros,
  PaginacionParams
} from '../types/superadmin.types'

// ============================================================================
// QUERY KEYS
// ============================================================================

export const superAdminEmpresasQueryKeys = {
  all: ['superadmin', 'empresas'] as const,
  lists: () => [...superAdminEmpresasQueryKeys.all, 'list'] as const,
  list: (filtros: EmpresasFiltros, paginacion: PaginacionParams) =>
    [...superAdminEmpresasQueryKeys.lists(), filtros, paginacion] as const,
}

// ============================================================================
// TYPES
// ============================================================================

interface UseSuperAdminEmpresasOptions {
  autoLoad?: boolean
  autoRefreshInterval?: number
  initialFilters?: EmpresasFiltros
  initialPagination?: PaginacionParams
}

interface UseSuperAdminEmpresasReturn {
  empresas: EmpresaConEstadisticas[]
  loading: boolean
  error: string | null
  filtros: EmpresasFiltros
  paginacion: PaginacionParams
  setFiltros: (filtros: EmpresasFiltros) => void
  setPaginacion: (paginacion: PaginacionParams) => void
  refetch: () => Promise<void>
  clearFiltros: () => void
}

// ============================================================================
// HOOK
// ============================================================================

export function useSuperAdminEmpresas(
  options: UseSuperAdminEmpresasOptions = {}
): UseSuperAdminEmpresasReturn {
  const {
    autoLoad = true,
    autoRefreshInterval,
    initialFilters = {},
    initialPagination = { page: 1, page_size: 20 }
  } = options

  const queryClient = useQueryClient()

  const [filtros, setFiltros] = useState<EmpresasFiltros>(initialFilters)
  const [paginacion, setPaginacion] = useState<PaginacionParams>(initialPagination)

  // Debounce para búsqueda
  const searchTimeoutRef = useRef<NodeJS.Timeout | null>(null)
  const [debouncedSearch, setDebouncedSearch] = useState<string | undefined>(initialFilters.search)

  // Debounce effect for search
  useEffect(() => {
    if (searchTimeoutRef.current) {
      clearTimeout(searchTimeoutRef.current)
    }

    searchTimeoutRef.current = setTimeout(() => {
      setDebouncedSearch(filtros.search)
    }, 500)

    return () => {
      if (searchTimeoutRef.current) {
        clearTimeout(searchTimeoutRef.current)
      }
    }
  }, [filtros.search])

  // Build effective filters with debounced search
  const effectiveFilters: EmpresasFiltros = {
    ...filtros,
    search: debouncedSearch
  }

  const empresasQuery = useQuery({
    queryKey: superAdminEmpresasQueryKeys.list(effectiveFilters, paginacion),
    queryFn: () => superAdminEmpresaService.getAllEmpresas(effectiveFilters, paginacion),
    staleTime: 5 * 60 * 1000,
    refetchOnWindowFocus: false,
    enabled: autoLoad,
    refetchInterval: autoRefreshInterval,
  })

  // Derivar datos
  const empresas = empresasQuery.data ?? []

  // Derivar error
  const error = empresasQuery.error
    ? (empresasQuery.error instanceof Error ? empresasQuery.error.message : 'Error al cargar empresas')
    : null

  /**
   * Refrescar datos manualmente
   */
  const refetch = useCallback(async () => {
    await queryClient.invalidateQueries({ queryKey: superAdminEmpresasQueryKeys.lists() })
  }, [queryClient])

  /**
   * Limpiar filtros
   */
  const clearFiltros = useCallback(() => {
    setFiltros({})
    setDebouncedSearch(undefined)
    setPaginacion(prev => ({ ...prev, page: 1 }))
  }, [])

  return {
    empresas,
    loading: empresasQuery.isLoading,
    error,
    filtros,
    paginacion,
    setFiltros,
    setPaginacion,
    refetch,
    clearFiltros
  }
}
