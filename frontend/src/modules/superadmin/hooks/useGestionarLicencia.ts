/**
 * Hook useGestionarLicencia
 * Sistema GESPRECON - Clean Architecture
 *
 * Hook para gestionar licencias de empresas desde SuperAdmin
 *
 * Responsabilidades:
 * - Manejar modificación de período de licencia
 * - Estados de loading/error
 * - Callbacks de éxito
 */

import { useState, useCallback } from 'react'
import { superAdminEmpresaService } from '../services/superadminEmpresa.service'
import type {
  GestionarLicenciaDTO,
  GestionarLicenciaResponse
} from '../types/superadmin.types'

// ============================================================================
// TYPES
// ============================================================================

interface UseGestionarLicenciaReturn {
  /**
   * Función para gestionar licencia de empresa
   */
  gestionarLicencia: (empresaId: string, dto: GestionarLicenciaDTO) => Promise<void>

  /**
   * Estado de gestión
   */
  isGestionando: boolean

  /**
   * Error si existe
   */
  error: string | null

  /**
   * Limpiar error
   */
  clearError: () => void
}

interface UseGestionarLicenciaOptions {
  /**
   * Callback al gestionar exitosamente
   */
  onSuccess?: (data: GestionarLicenciaResponse['data']) => void

  /**
   * Callback en caso de error
   */
  onError?: (error: Error) => void
}

// ============================================================================
// HOOK
// ============================================================================

export function useGestionarLicencia(
  options: UseGestionarLicenciaOptions = {}
): UseGestionarLicenciaReturn {
  const { onSuccess, onError } = options

  // ---------------------------------------------------------------------------
  // Estado
  // ---------------------------------------------------------------------------

  const [isGestionando, setIsGestionando] = useState(false)
  const [error, setError] = useState<string | null>(null)

  // ---------------------------------------------------------------------------
  // Funciones
  // ---------------------------------------------------------------------------

  /**
   * Gestionar licencia de empresa
   */
  const gestionarLicencia = useCallback(
    async (empresaId: string, dto: GestionarLicenciaDTO) => {
      setIsGestionando(true)
      setError(null)

      try {
        const data = await superAdminEmpresaService.gestionarLicencia(empresaId, dto)

        // Callback de éxito
        if (onSuccess) {
          onSuccess(data)
        }
      } catch (err) {
        const errorMessage = err instanceof Error ? err.message : 'Error al gestionar licencia'
        setError(errorMessage)

        // Callback de error
        if (onError && err instanceof Error) {
          onError(err)
        }

        throw err
      } finally {
        setIsGestionando(false)
      }
    },
    [onSuccess, onError]
  )

  /**
   * Limpiar error
   */
  const clearError = useCallback(() => {
    setError(null)
  }, [])

  // ---------------------------------------------------------------------------
  // Return
  // ---------------------------------------------------------------------------

  return {
    gestionarLicencia,
    isGestionando,
    error,
    clearError
  }
}
