/**
 * Hook para gestión de estadísticas de empresa
 * Sistema GESPRECON - Clean Architecture
 *
 * Migrado a TanStack Query para manejo automático de cache,
 * deduplicación de requests y revalidación.
 */

import { useQuery, useQueryClient } from '@tanstack/react-query'
import { empresaService } from '../services/empresa.service'
import type { EmpresaEstadisticas } from '../types/empresa.types'

// ============================================================================
// QUERY KEYS
// ============================================================================

export const empresaStatsQueryKeys = {
  all: ['empresa-stats'] as const,
  stats: () => [...empresaStatsQueryKeys.all, 'stats'] as const,
}

// ============================================================================
// TIPOS
// ============================================================================

export interface UseEmpresaStatsReturn {
  /** Estadísticas de la empresa */
  stats: EmpresaEstadisticas | null
  /** Estado de carga */
  loading: boolean
  /** Error durante carga (si existe) */
  error: string | null
  /** Recargar estadísticas */
  refetch: () => Promise<void>
  /** Limpiar errores */
  clearError: () => void
}

// ============================================================================
// HOOK
// ============================================================================

/**
 * Hook para obtener estadísticas de la empresa
 *
 * @example
 * ```tsx
 * const { stats, loading, error, refetch } = useEmpresaStats()
 *
 * if (loading) return <Loading />
 * if (error) return <Error message={error} />
 * if (!stats) return null
 *
 * return (
 *   <div>
 *     <p>Usuarios activos: {stats.usuariosActivos}</p>
 *     <p>Vigencias: {stats.vigencias}</p>
 *   </div>
 * )
 * ```
 */
export function useEmpresaStats(): UseEmpresaStatsReturn {
  const queryClient = useQueryClient()

  const query = useQuery({
    queryKey: empresaStatsQueryKeys.stats(),
    queryFn: () => empresaService.getEstadisticas(),
    staleTime: 5 * 60 * 1000, // 5 minutos
    refetchOnWindowFocus: false,
  })

  const refetch = async () => {
    await queryClient.invalidateQueries({ queryKey: empresaStatsQueryKeys.stats() })
  }

  const clearError = () => {
    queryClient.resetQueries({ queryKey: empresaStatsQueryKeys.stats() })
  }

  return {
    stats: query.data ?? null,
    loading: query.isLoading,
    error: query.error ? (query.error instanceof Error ? query.error.message : 'Error al cargar estadísticas') : null,
    refetch,
    clearError,
  }
}
