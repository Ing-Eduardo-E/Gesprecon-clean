/**
 * Servicio API para Permisos
 * Sistema GESPRECON - Frontend
 * 
 * Maneja las peticiones relacionadas con permisos de usuarios
 */

import type { MisPermisosResponse } from '@/types/permisos.types'

const API_BASE_URL = import.meta.env.VITE_API_URL || 'http://localhost:8000/api'

/**
 * Obtener permisos del usuario autenticado
 * 
 * GET /auth/mis-permisos/
 * 
 * @returns Promise con los permisos del usuario agrupados por módulo
 * @throws Error si la petición falla
 */
export const obtenerMisPermisos = async (): Promise<MisPermisosResponse> => {
  const token = localStorage.getItem('accessToken') || sessionStorage.getItem('accessToken')
  
  if (!token) {
    throw new Error('No hay token de autenticación')
  }

  const response = await fetch(`${API_BASE_URL}/auth/mis-permisos/`, {
    method: 'GET',
    headers: {
      'Content-Type': 'application/json',
      'Authorization': `Bearer ${token}`
    }
  })

  if (!response.ok) {
    if (response.status === 401) {
      throw new Error('No autenticado')
    }
    throw new Error(`Error al obtener permisos: ${response.statusText}`)
  }

  const data: MisPermisosResponse = await response.json()
  return data
}

/**
 * Servicio de permisos
 */
export const permisosService = {
  obtenerMisPermisos
}

// Re-exportar tipos para conveniencia
export type { MisPermisosResponse } from '@/types/permisos.types'

export default permisosService
