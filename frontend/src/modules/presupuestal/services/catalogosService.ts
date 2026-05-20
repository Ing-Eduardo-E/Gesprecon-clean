/**
 * Servicio para manejo de catálogos presupuestales
 * Conecta con los endpoints del backend
 */

import api from '@/services/api'
import { logger } from '@/utils/logger'
import {
  TipoEmpresa,
  TipoPresupuesto
} from '../shared/types/presupuestal.types'
import type { CatalogosResponse } from '../shared/types/presupuestal.types'

// Tipo para errores de API
interface ApiError {
  response?: {
    data?: unknown
    status?: number
  }
  message?: string
}

class CatalogosService {
  
  /**
   * Obtiene catálogos según el tipo de empresa y presupuesto
   */
  async obtenerCatalogos(
    tipoEmpresa: TipoEmpresa,
    tipoPresupuesto: TipoPresupuesto
  ): Promise<CatalogosResponse> {
    let endpoint = ''
    
    try {
      // Determinar endpoint según tipo de empresa y presupuesto
      if (tipoEmpresa === TipoEmpresa.ENTIDAD_PUBLICA) {
        // CCPET para entidades públicas
        endpoint = tipoPresupuesto === TipoPresupuesto.INGRESO 
          ? 'presupuestal/catalogos/ccpet/ingresos/'
          : 'presupuestal/catalogos/ccpet/gastos/'
      } else {
        // EICE para empresas industriales y comerciales
        endpoint = tipoPresupuesto === TipoPresupuesto.INGRESO
          ? 'presupuestal/catalogos/eice/ingresos/'
          : 'presupuestal/catalogos/eice/gastos/'
      }

      logger.debug('📦 Obteniendo catálogos:', {
        tipoPresupuesto,
        endpoint: endpoint,
        hasToken: !!(localStorage.getItem('accessToken') || localStorage.getItem('access_token') || localStorage.getItem('token'))
      })

      const response = await api.get<CatalogosResponse>(endpoint)
      
      logger.debug('✅ Catálogos obtenidos exitosamente:', {
        endpoint: endpoint,
        totalCatalogos: response.data?.results?.length || 0
      })
      
      return response.data
      
    } catch (error: unknown) {
      const apiError = error as ApiError
      logger.error('❌ Error obteniendo catálogos:', {
        endpoint: endpoint,
        error: apiError.response?.data || apiError.message,
        status: apiError.response?.status,
        hasToken: !!(localStorage.getItem('accessToken') || localStorage.getItem('access_token') || localStorage.getItem('token'))
      })
      
      if (apiError.response?.status === 401) {
        throw new Error('Sesión expirada. Por favor, inicie sesión nuevamente.')
      }
      
      throw new Error('Error al cargar catálogos presupuestales')
    }
  }

  /**
   * Obtiene el estado general de todos los catálogos
   */
  async obtenerEstadoCatalogos() {
    try {
      const response = await api.get('presupuestal/catalogos/status/')
      return response.data
    } catch (error) {
      logger.error('Error obteniendo estado de catálogos:', error)
      throw new Error('Error al verificar estado de catálogos')
    }
  }

  /**
   * Obtiene los tipos disponibles de catálogos
   */
  async obtenerTiposDisponibles() {
    try {
      const response = await api.get('presupuestal/catalogos/tipos/')
      return response.data
    } catch (error) {
      logger.error('Error obteniendo tipos disponibles:', error)
      throw new Error('Error al cargar tipos de catálogos')
    }
  }

  /**
   * Determina qué endpoints debe usar según el tipo de empresa
   */
  determinarEndpoints(tipoEmpresa: TipoEmpresa) {
    if (tipoEmpresa === TipoEmpresa.ENTIDAD_PUBLICA) {
      return {
        ingresos: 'presupuestal/catalogos/ccpet/ingresos/',
        gastos: 'presupuestal/catalogos/ccpet/gastos/',
        descripcion: 'CCPET - Clasificación Presupuestal del Sector Público Territorial'
      }
    } else {
      return {
        ingresos: 'presupuestal/catalogos/eice/ingresos/',
        gastos: 'presupuestal/catalogos/eice/gastos/',
        descripcion: 'EICE - Empresas Industriales y Comerciales del Estado'
      }
    }
  }
}

// Exportar instancia única del servicio
export const catalogosService = new CatalogosService()