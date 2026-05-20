/**
 * Hook para gestión de Centros de Costo
 * Migrado a TanStack Query
 */

import { useQuery, useQueryClient } from '@tanstack/react-query'
import CentroCostoService, { CentroCosto } from '../services/centro-costo.service'

export const centrosCostoQueryKeys = {
  all: ['contabilidad', 'centros-costo'] as const,
  lists: () => [...centrosCostoQueryKeys.all, 'list'] as const,
  list: (filtros?: Record<string, unknown>) => [...centrosCostoQueryKeys.lists(), filtros] as const,
}

export const useCentrosCosto = (filtros?: Record<string, unknown>) => {
  const queryClient = useQueryClient()

  const query = useQuery({
    queryKey: centrosCostoQueryKeys.list(filtros),
    queryFn: () => CentroCostoService.obtenerCentrosCosto(filtros),
    staleTime: 5 * 60 * 1000,
    refetchOnWindowFocus: false,
  })

  const responseData = query.data
  const centros: CentroCosto[] = responseData?.success ? responseData.data.results : []
  const error = query.error
    ? (query.error instanceof Error ? query.error.message : 'Error al conectar con el servidor')
    : responseData && !responseData.success
      ? (responseData.message || 'Error al obtener centros de costo')
      : null

  return {
    centros,
    loading: query.isLoading,
    error,
    refrescar: () => { queryClient.invalidateQueries({ queryKey: centrosCostoQueryKeys.lists() }) }
  }
}
