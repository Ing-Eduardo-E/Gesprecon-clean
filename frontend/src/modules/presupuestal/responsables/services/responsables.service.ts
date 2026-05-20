import api from '@/services/api'
import type { ResponsableLista, ResponsableCreateUpdate, TipoResponsableOption, RolFirmaOption } from '../types/responsables.types'
import { logger } from '@/utils/logger'

const BASE = '/responsables-documentos'

export const responsablesService = {
  async listar(params?: Record<string, unknown>): Promise<ResponsableLista[]> {
    try {
      const response = await api.get(`${BASE}/`, { params })
      // manejar paginación si aplica
      if (response.data?.results) return response.data.results
      return Array.isArray(response.data) ? response.data : []
    } catch (error) {
      // Si el endpoint no existe (404), retornar lista vacía
      logger.warn('⚠️ [responsablesService] Endpoint responsables-documentos no disponible, usando fallback')
      return []
    }
  },

  async listarActivos(): Promise<ResponsableLista[]> {
    try {
      const response = await api.get(`${BASE}/activos/`)
      return Array.isArray(response.data) ? response.data : response.data?.results || []
    } catch (error) {
      logger.warn('⚠️ [responsablesService] No se pudo cargar responsables activos')
      return []
    }
  },

  async tipos(): Promise<TipoResponsableOption[]> {
    try {
      const response = await api.get(`${BASE}/tipos/`)
      return Array.isArray(response.data) ? response.data : []
    } catch (error) {
      logger.warn('⚠️ [responsablesService] No se pudo cargar tipos de responsables')
      return []
    }
  },

  async roles(): Promise<RolFirmaOption[]> {
    try {
      const response = await api.get(`${BASE}/roles/`)
      return Array.isArray(response.data) ? response.data : []
    } catch (error) {
      logger.warn('⚠️ [responsablesService] No se pudo cargar roles de firma')
      return []
    }
  },

  async obtener(id: number): Promise<ResponsableLista> {
    const response = await api.get(`${BASE}/${id}/`)
    return response.data
  },

  async crear(payload: ResponsableCreateUpdate): Promise<ResponsableLista> {
    const response = await api.post(`${BASE}/`, payload)
    return response.data
  },

  async crearMultiple(payload: ResponsableCreateUpdate): Promise<{ mensaje: string; cantidad_creados: number; responsables: ResponsableLista[] }> {
    const response = await api.post(`${BASE}/crear_multiple/`, payload)
    return response.data
  },

  async actualizar(id: number, payload: ResponsableCreateUpdate): Promise<ResponsableLista> {
    const response = await api.put(`${BASE}/${id}/`, payload)
    return response.data
  },

  async eliminar(id: number): Promise<void> {
    await api.delete(`${BASE}/${id}/`)
  },

  async eliminarMultiples(ids: number[]): Promise<void> {
    // Eliminar cada registro individualmente, ignorando errores 404
    const resultados = await Promise.allSettled(
      ids.map(id => api.delete(`${BASE}/${id}/`))
    )
    
    // Log de resultados para debugging
    const exitosos = resultados.filter(r => r.status === 'fulfilled').length
    const fallidos = resultados.filter(r => r.status === 'rejected').length
    
    if (fallidos > 0) {
      logger.warn(`⚠️ eliminarMultiples: ${exitosos} exitosos, ${fallidos} fallidos`)
      resultados.forEach((r, i) => {
        if (r.status === 'rejected') {
          logger.warn(`  - ID ${ids[i]}: ${r.reason?.message || 'Error desconocido'}`)
        }
      })
    }
    
    // Si todos fallaron, lanzar error
    if (exitosos === 0 && ids.length > 0) {
      throw new Error('No se pudo eliminar ningún registro')
    }
  },

  async activar(id: number): Promise<ResponsableLista> {
    const response = await api.post(`${BASE}/${id}/activar/`)
    return response.data
  },

  async inactivar(id: number): Promise<ResponsableLista> {
    const response = await api.post(`${BASE}/${id}/inactivar/`)
    return response.data
  }
}

export default responsablesService
