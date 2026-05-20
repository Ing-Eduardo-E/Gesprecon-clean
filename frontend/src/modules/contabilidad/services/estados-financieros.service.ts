/**
 * Servicio para Estados Financieros
 */

import api from '@/services/api'
import { getTodayISO } from '@/utils/dateUtils'
import { logger } from '@/utils/logger'
import type {
  ApiResponse,
  PaginatedResponse
} from '../types/contabilidad.types'
import type {
  EstadoFinanciero,
  BalanceGeneral,
  EstadoResultados,
  FiltrosEstadosFinancieros,
  FormularioEstadoFinanciero,
  OpcionesExportacionEstadosFinancieros
} from '../types/estados-financieros.types'

const BASE_URL = '/contabilidad/estados-financieros'

/**
 * Servicio para gestión de estados financieros
 */
class EstadosFinancierosService {
  
  /**
   * Obtiene lista de estados financieros con filtros
   */
  static async obtenerEstadosFinancieros(
    filtros?: FiltrosEstadosFinancieros
  ): Promise<ApiResponse<PaginatedResponse<EstadoFinanciero>>> {
    try {
      const params = new URLSearchParams()
      
      if (filtros) {
        Object.entries(filtros).forEach(([key, value]) => {
          if (value !== undefined && value !== null && value !== '') {
            params.append(key, String(value))
          }
        })
      }

      const queryString = params.toString()
      const url = queryString ? `${BASE_URL}/?${queryString}` : `${BASE_URL}/`
      
      const response = await api.get<ApiResponse<PaginatedResponse<EstadoFinanciero>>>(url)
      return response.data
    } catch (error) {
      logger.error('Error al obtener estados financieros:', error)
      throw error
    }
  }

  /**
   * Genera un estado financiero
   */
  static async generarEstadoFinanciero(
    datos: FormularioEstadoFinanciero
  ): Promise<ApiResponse<EstadoFinanciero>> {
    try {
      const response = await api.post<ApiResponse<EstadoFinanciero>>(
        `${BASE_URL}/generar/`,
        datos
      )
      return response.data
    } catch (error) {
      logger.error('Error al generar estado financiero:', error)
      throw error
    }
  }

  /**
   * Obtiene un estado financiero específico
   */
  static async obtenerEstadoFinanciero(
    estadoId: string
  ): Promise<ApiResponse<EstadoFinanciero>> {
    try {
      const response = await api.get<ApiResponse<EstadoFinanciero>>(
        `${BASE_URL}/${estadoId}/`
      )
      return response.data
    } catch (error) {
      logger.error('Error al obtener estado financiero:', error)
      throw error
    }
  }

  /**
   * Genera balance general
   */
  static async generarBalanceGeneral(
    periodoId: string,
    opciones?: Record<string, unknown>
  ): Promise<ApiResponse<BalanceGeneral>> {
    try {
      const response = await api.post<ApiResponse<BalanceGeneral>>(
        `${BASE_URL}/balance-general/`,
        {
          periodo: periodoId,
          ...opciones
        }
      )
      return response.data
    } catch (error) {
      logger.error('Error al generar balance general:', error)
      throw error
    }
  }

  /**
   * Genera estado de resultados
   */
  static async generarEstadoResultados(
    periodoId: string,
    opciones?: Record<string, unknown>
  ): Promise<ApiResponse<EstadoResultados>> {
    try {
      const response = await api.post<ApiResponse<EstadoResultados>>(
        `${BASE_URL}/estado-resultados/`,
        {
          periodo: periodoId,
          ...opciones
        }
      )
      return response.data
    } catch (error) {
      logger.error('Error al generar estado de resultados:', error)
      throw error
    }
  }

  /**
   * Exporta estados financieros
   */
  static async exportarEstadosFinancieros(
    estadoId: string,
    opciones: OpcionesExportacionEstadosFinancieros
  ): Promise<Blob> {
    try {
      const response = await api.post(
        `${BASE_URL}/${estadoId}/exportar/`,
        opciones,
        {
          responseType: 'blob'
        }
      )
      
      // Crear URL y descargar archivo
      const url = window.URL.createObjectURL(new Blob([response.data]))
      const link = document.createElement('a')
      link.href = url
      link.setAttribute(
        'download',
        `estado_financiero_${getTodayISO()}.${opciones.formato}`
      )
      document.body.appendChild(link)
      link.click()
      link.remove()
      window.URL.revokeObjectURL(url)
      
      return response.data
    } catch (error) {
      logger.error('Error al exportar estado financiero:', error)
      throw error
    }
  }
}

export default EstadosFinancierosService