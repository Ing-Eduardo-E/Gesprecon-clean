/**
 * Hook principal para gestión de empresa
 * Sistema GESPRECON - Clean Architecture
 * Migrado a TanStack Query
 *
 * Principios aplicados:
 * - Single Responsibility: Solo maneja lógica de obtención de empresa
 * - Dependency Inversion: Recibe servicio como parámetro (inyectable)
 * - Separation of Concerns: Separa lógica de negocio de UI
 */

import { useCallback, useMemo } from 'react'
import { useQuery, useQueryClient } from '@tanstack/react-query'
import type { IEmpresaService } from '../types/empresa.types'
import { empresaService, ApiError, InactiveEmpresaError } from '../services/empresa.service'
import { mapApiDataToEntity } from '../domain/mappers/empresa.mapper'
import { EmpresaEntity } from '../domain/entities/Empresa.entity'

// ============================================================================
// QUERY KEYS
// ============================================================================

export const empresaQueryKeys = {
  all: ['gestion-empresas', 'empresa'] as const,
  detail: () => [...empresaQueryKeys.all, 'detail'] as const,
}

// ============================================================================
// TIPOS
// ============================================================================

/**
 * Estado del hook
 */
interface UseEmpresaState {
  empresa: EmpresaEntity | null
  loading: boolean
  error: string | null
  isInactive: boolean
  supportEmail: string | null
}

/**
 * Opciones del hook
 */
interface UseEmpresaOptions {
  /**
   * Servicio a usar (permite inyección de dependencias para testing)
   */
  service?: IEmpresaService

  /**
   * Auto-cargar datos al montar
   * @default true
   */
  autoLoad?: boolean

  /**
   * Intervalo de revalidación automática (ms)
   * @default null (sin revalidación automática)
   */
  revalidateInterval?: number | null

  /**
   * Callback cuando se obtiene empresa exitosamente
   */
  onSuccess?: (empresa: EmpresaEntity) => void

  /**
   * Callback cuando ocurre un error
   */
  onError?: (error: Error) => void
}

/**
 * Resultado del hook
 */
interface UseEmpresaResult extends UseEmpresaState {
  /**
   * Función para recargar datos
   */
  refetch: () => Promise<void>

  /**
   * Función para limpiar estado
   */
  clear: () => void

  /**
   * Verificar si hay datos cargados
   */
  hasData: boolean
}

// ============================================================================
// HOOK PRINCIPAL
// ============================================================================

/**
 * Hook para gestionar información de empresa
 *
 * @example
 * ```tsx
 * function MyComponent() {
 *   const { empresa, loading, error, refetch } = useEmpresa()
 *
 *   if (loading) return <Loading />
 *   if (error) return <Error message={error} />
 *   if (!empresa) return null
 *
 *   return <div>{empresa.getDisplayName()}</div>
 * }
 * ```
 */
export function useEmpresa(options: UseEmpresaOptions = {}): UseEmpresaResult {
  const {
    service = empresaService,
    autoLoad = true,
    revalidateInterval = null,
    onSuccess,
    onError
  } = options

  const queryClient = useQueryClient()

  const empresaQuery = useQuery({
    queryKey: empresaQueryKeys.detail(),
    queryFn: async () => {
      const data = await service.getEmpresa()
      const entity = mapApiDataToEntity(data)
      return entity
    },
    staleTime: 5 * 60 * 1000,
    refetchOnWindowFocus: false,
    enabled: autoLoad,
    refetchInterval: revalidateInterval && revalidateInterval > 0 ? revalidateInterval : undefined,
  })

  // Handle callbacks via derived state
  // Note: onSuccess/onError callbacks are called during render derivation,
  // but since they're typically stable refs this is acceptable
  const empresa = empresaQuery.data ?? null

  // Derive error state with InactiveEmpresaError support
  const errorState = useMemo(() => {
    if (!empresaQuery.error) {
      return { error: null, isInactive: false, supportEmail: null }
    }

    const err = empresaQuery.error
    let errorMessage = 'Error al cargar información de empresa'
    let isInactive = false
    let supportEmail: string | null = null

    if (err instanceof InactiveEmpresaError) {
      errorMessage = err.message
      isInactive = true
      supportEmail = err.supportEmail || null
    } else if (err instanceof ApiError) {
      errorMessage = err.message
    } else if (err instanceof Error) {
      errorMessage = err.message
    }

    return { error: errorMessage, isInactive, supportEmail }
  }, [empresaQuery.error])

  // Fire callbacks
  useMemo(() => {
    if (empresa && onSuccess) {
      onSuccess(empresa)
    }
  }, [empresa, onSuccess])

  useMemo(() => {
    if (empresaQuery.error && onError && empresaQuery.error instanceof Error) {
      onError(empresaQuery.error)
    }
  }, [empresaQuery.error, onError])

  /**
   * Refetch - Recargar datos manualmente
   */
  const refetch = useCallback(async () => {
    await queryClient.invalidateQueries({ queryKey: empresaQueryKeys.detail() })
  }, [queryClient])

  /**
   * Limpiar estado (reset query cache for this key)
   */
  const clear = useCallback(() => {
    queryClient.removeQueries({ queryKey: empresaQueryKeys.detail() })
  }, [queryClient])

  return {
    empresa,
    loading: empresaQuery.isLoading,
    error: errorState.error,
    isInactive: errorState.isInactive,
    supportEmail: errorState.supportEmail,
    refetch,
    clear,
    hasData: empresa !== null
  }
}

// ============================================================================
// HOOK DERIVADO - Solo lectura de empresa
// ============================================================================

/**
 * Hook simplificado para solo leer empresa
 * No incluye funciones de refetch/clear
 */
export function useEmpresaData(
  options?: Omit<UseEmpresaOptions, 'onSuccess' | 'onError'>
): EmpresaEntity | null {
  const { empresa } = useEmpresa(options)
  return empresa
}

// ============================================================================
// HOOK DERIVADO - Estado de empresa
// ============================================================================

/**
 * Hook para obtener solo estado de carga
 */
export function useEmpresaLoadingState(
  options?: UseEmpresaOptions
): Pick<UseEmpresaState, 'loading' | 'error'> {
  const { loading, error } = useEmpresa(options)
  return { loading, error }
}
