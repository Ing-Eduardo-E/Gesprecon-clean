/**
 * Hook para activar/desactivar administradores de empresas
 * Sistema GESPRECON - Clean Architecture
 */

import { useState } from 'react'
import type { ToggleEstadoAdminDTO } from '../types/superadmin.types'
import { superAdminUsuariosService } from '../services/superadminUsuarios.service'

interface UseToggleEstadoUsuarioReturn {
  toggleEstado: (usuarioId: string, dto: ToggleEstadoAdminDTO) => Promise<void>
  loading: boolean
  error: string | null
  success: boolean
}

export function useToggleEstadoUsuario(): UseToggleEstadoUsuarioReturn {
  const [loading, setLoading] = useState<boolean>(false)
  const [error, setError] = useState<string | null>(null)
  const [success, setSuccess] = useState<boolean>(false)

  const toggleEstado = async (usuarioId: string, dto: ToggleEstadoAdminDTO) => {
    setLoading(true)
    setError(null)
    setSuccess(false)

    try {
      await superAdminUsuariosService.toggleEstadoAdministrador(usuarioId, dto)
      setSuccess(true)
    } catch (err) {
      const errorMessage = err instanceof Error
        ? err.message
        : 'Error al cambiar estado del administrador'
      setError(errorMessage)
      throw err // Re-throw para que el componente pueda manejarlo si es necesario
    } finally {
      setLoading(false)
    }
  }

  return {
    toggleEstado,
    loading,
    error,
    success
  }
}
