/**
 * Hook useCrearEmpresaSuperAdmin
 * Sistema GESPRECON - Clean Architecture
 *
 * Hook para crear nuevas empresas desde SuperAdmin
 *
 * Responsabilidades:
 * - Manejar creación de empresa
 * - Validar datos con Zod
 * - Estados de loading/error
 * - Callback de éxito
 */

import { useState } from 'react'
import { superAdminEmpresaService } from '../services/superadminEmpresa.service'
import type { CrearEmpresaSuperAdminDTO } from '../types/superadmin.types'

// ============================================================================
// TYPES
// ============================================================================

interface UseCrearEmpresaReturn {
  /**
   * Función para crear empresa
   */
  crearEmpresa: (dto: CrearEmpresaSuperAdminDTO) => Promise<void>

  /**
   * Estado de carga
   */
  isCreating: boolean

  /**
   * Error si existe
   */
  error: string | null

  /**
   * Limpiar error
   */
  clearError: () => void
}

interface UseCrearEmpresaOptions {
  /**
   * Callback al crear exitosamente
   */
  onSuccess?: (data: Record<string, unknown>) => void

  /**
   * Callback en caso de error
   */
  onError?: (error: Error) => void
}

// ============================================================================
// HOOK
// ============================================================================

export function useCrearEmpresaSuperAdmin(
  options: UseCrearEmpresaOptions = {}
): UseCrearEmpresaReturn {
  const { onSuccess, onError } = options

  // ---------------------------------------------------------------------------
  // Estado
  // ---------------------------------------------------------------------------

  const [isCreating, setIsCreating] = useState(false)
  const [error, setError] = useState<string | null>(null)

  // ---------------------------------------------------------------------------
  // Funciones
  // ---------------------------------------------------------------------------

  /**
   * Crear empresa
   */
  const crearEmpresa = async (dto: CrearEmpresaSuperAdminDTO) => {
    setIsCreating(true)
    setError(null)

    try {
      const empresaData = await superAdminEmpresaService.crearEmpresa(dto)

      // Callback de éxito con datos completos
      if (onSuccess) {
        onSuccess({ empresa: empresaData })
      }
    } catch (err) {
      const errorMessage = err instanceof Error ? err.message : 'Error al crear empresa'
      setError(errorMessage)

      // Callback de error
      if (onError && err instanceof Error) {
        onError(err)
      }

      throw err
    } finally {
      setIsCreating(false)
    }
  }

  /**
   * Limpiar error
   */
  const clearError = () => {
    setError(null)
  }

  // ---------------------------------------------------------------------------
  // Return
  // ---------------------------------------------------------------------------

  return {
    crearEmpresa,
    isCreating,
    error,
    clearError
  }
}
