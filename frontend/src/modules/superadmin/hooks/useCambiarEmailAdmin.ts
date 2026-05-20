/**
 * Hook para cambiar email de administradores de empresas
 * Sistema GESPRECON - Clean Architecture
 */

import { useState } from 'react'
import type { CambiarEmailAdminDTO, CambiarEmailAdminResponse } from '../types/superadmin.types'
import { superAdminUsuariosService } from '../services/superadminUsuarios.service'

interface UseCambiarEmailAdminReturn {
  cambiarEmail: (usuarioId: string, dto: CambiarEmailAdminDTO) => Promise<CambiarEmailAdminResponse['data']>
  loading: boolean
  error: string | null
  success: boolean
}

export function useCambiarEmailAdmin(): UseCambiarEmailAdminReturn {
  const [loading, setLoading] = useState<boolean>(false)
  const [error, setError] = useState<string | null>(null)
  const [success, setSuccess] = useState<boolean>(false)

  const cambiarEmail = async (usuarioId: string, dto: CambiarEmailAdminDTO) => {
    setLoading(true)
    setError(null)
    setSuccess(false)

    try {
      const result = await superAdminUsuariosService.cambiarEmailAdministrador(usuarioId, dto)
      setSuccess(true)
      return result
    } catch (err) {
      const errorMessage = err instanceof Error
        ? err.message
        : 'Error al cambiar email del administrador'
      setError(errorMessage)
      throw err // Re-throw para que el componente pueda manejarlo
    } finally {
      setLoading(false)
    }
  }

  return {
    cambiarEmail,
    loading,
    error,
    success
  }
}
