/**
 * Hook useEditarEmpresaSuperAdmin
 * Sistema GESPRECON - Clean Architecture
 *
 * Hook para editar empresas desde SuperAdmin
 *
 * Responsabilidades:
 * - Manejar edición de empresa
 * - Toggle de estado (activar/desactivar)
 * - Estados de loading/error
 * - Callbacks de éxito
 */

import { useState } from 'react'
import { superAdminEmpresaService } from '../services/superadminEmpresa.service'
import type {
  EmpresaConEstadisticas,
  EditarEmpresaSuperAdminDTO
} from '../types/superadmin.types'

// ============================================================================
// TYPES
// ============================================================================

interface UseEditarEmpresaReturn {
  /**
   * Función para editar empresa
   */
  editarEmpresa: (empresaId: string, dto: EditarEmpresaSuperAdminDTO) => Promise<void>

  /**
   * Función para toggle estado (activar/desactivar)
   */
  toggleEstado: (empresaId: string, razon?: string) => Promise<void>

  /**
   * Estado de edición
   */
  isEditing: boolean

  /**
   * Estado de toggle
   */
  isTogglingEstado: boolean

  /**
   * Error si existe
   */
  error: string | null

  /**
   * Limpiar error
   */
  clearError: () => void
}

interface UseEditarEmpresaOptions {
  /**
   * Callback al editar exitosamente
   */
  onEditSuccess?: (data: EmpresaConEstadisticas) => void

  /**
   * Callback al cambiar estado exitosamente
   */
  onToggleSuccess?: (data: { empresa_id: string; activa: boolean; mensaje: string }) => void

  /**
   * Callback en caso de error
   */
  onError?: (error: Error) => void
}

// ============================================================================
// HOOK
// ============================================================================

export function useEditarEmpresaSuperAdmin(
  options: UseEditarEmpresaOptions = {}
): UseEditarEmpresaReturn {
  const { onEditSuccess, onToggleSuccess, onError } = options

  // ---------------------------------------------------------------------------
  // Estado
  // ---------------------------------------------------------------------------

  const [isEditing, setIsEditing] = useState(false)
  const [isTogglingEstado, setIsTogglingEstado] = useState(false)
  const [error, setError] = useState<string | null>(null)

  // ---------------------------------------------------------------------------
  // Funciones
  // ---------------------------------------------------------------------------

  /**
   * Editar empresa
   */
  const editarEmpresa = async (empresaId: string, dto: EditarEmpresaSuperAdminDTO) => {
    setIsEditing(true)
    setError(null)

    try {
      const data = await superAdminEmpresaService.editarEmpresa(empresaId, dto)

      // Callback de éxito
      if (onEditSuccess) {
        onEditSuccess(data)
      }
    } catch (err) {
      const errorMessage = err instanceof Error ? err.message : 'Error al editar empresa'
      setError(errorMessage)

      // Callback de error
      if (onError && err instanceof Error) {
        onError(err)
      }

      throw err
    } finally {
      setIsEditing(false)
    }
  }

  /**
   * Toggle estado de empresa
   */
  const toggleEstado = async (empresaId: string, razon?: string) => {
    setIsTogglingEstado(true)
    setError(null)

    try {
      const data = await superAdminEmpresaService.toggleEstado(empresaId, razon)

      // Callback de éxito
      if (onToggleSuccess) {
        onToggleSuccess(data)
      }
    } catch (err) {
      const errorMessage = err instanceof Error ? err.message : 'Error al cambiar estado'
      setError(errorMessage)

      // Callback de error
      if (onError && err instanceof Error) {
        onError(err)
      }

      throw err
    } finally {
      setIsTogglingEstado(false)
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
    editarEmpresa,
    toggleEstado,
    isEditing,
    isTogglingEstado,
    error,
    clearError
  }
}
