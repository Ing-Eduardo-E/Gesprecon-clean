/**
 * Hook para gestión de administradores de empresas (SuperAdmin)
 * Sistema GESPRECON - Migrado a TanStack Query
 */

import { useState, useCallback } from 'react'
import { useQuery, useQueryClient } from '@tanstack/react-query'
import type { UsuarioAdmin, UsuariosAdminFiltros } from '../types/superadmin.types'
import { superAdminUsuariosService } from '../services/superadminUsuarios.service'

// ============================================================================
// QUERY KEYS
// ============================================================================

export const superAdminUsuariosQueryKeys = {
  all: ['superadmin', 'usuarios'] as const,
  lists: () => [...superAdminUsuariosQueryKeys.all, 'list'] as const,
  list: (filtros: UsuariosAdminFiltros) => [...superAdminUsuariosQueryKeys.lists(), filtros] as const,
}

// ============================================================================
// TYPES
// ============================================================================

interface UseSuperAdminUsuariosOptions {
  autoLoad?: boolean
  filtrosIniciales?: UsuariosAdminFiltros
}

interface UseSuperAdminUsuariosReturn {
  // Estado
  usuarios: UsuarioAdmin[]
  loading: boolean
  error: string | null

  // Filtros
  filtros: UsuariosAdminFiltros
  setFiltros: (filtros: UsuariosAdminFiltros) => void
  clearFiltros: () => void

  // Operaciones
  refetch: () => Promise<void>

  // Metadatos
  total: number
}

const FILTROS_INICIALES: UsuariosAdminFiltros = {
  ordering: '-date_joined'
}

// ============================================================================
// HOOK PRINCIPAL
// ============================================================================

export function useSuperAdminUsuarios(
  options: UseSuperAdminUsuariosOptions = {}
): UseSuperAdminUsuariosReturn {
  const { autoLoad = true, filtrosIniciales = FILTROS_INICIALES } = options
  const queryClient = useQueryClient()

  const [filtros, setFiltros] = useState<UsuariosAdminFiltros>(filtrosIniciales)

  const usuariosQuery = useQuery({
    queryKey: superAdminUsuariosQueryKeys.list(filtros),
    queryFn: () => superAdminUsuariosService.getAllAdministradores(filtros),
    staleTime: 5 * 60 * 1000,
    refetchOnWindowFocus: false,
    enabled: autoLoad,
  })

  // Derivar datos
  const responseData = usuariosQuery.data
  const usuarios = responseData?.usuarios ?? []
  const total = responseData?.total ?? 0

  // Derivar error
  const error = usuariosQuery.error
    ? (usuariosQuery.error instanceof Error ? usuariosQuery.error.message : 'Error al cargar administradores')
    : null

  /**
   * Recargar datos manualmente
   */
  const refetch = useCallback(async () => {
    await queryClient.invalidateQueries({ queryKey: superAdminUsuariosQueryKeys.lists() })
  }, [queryClient])

  /**
   * Limpiar filtros y recargar
   */
  const clearFiltros = useCallback(() => {
    setFiltros(FILTROS_INICIALES)
  }, [])

  return {
    // Estado
    usuarios,
    loading: usuariosQuery.isLoading,
    error,

    // Filtros
    filtros,
    setFiltros,
    clearFiltros,

    // Operaciones
    refetch,

    // Metadatos
    total
  }
}
