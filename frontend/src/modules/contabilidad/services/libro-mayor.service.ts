/**
 * Servicio para Libro Mayor
 */

import api from '@/services/api'
import { getTodayISO } from '@/utils/dateUtils'
import type {
  ApiResponse,
  PaginatedResponse
} from '../types/contabilidad.types'
import type {
import { logger } from '@/utils/logger'
  LibroMayor,
  LibroMayorConPropiedades,
  FiltrosLibroMayor,
  FormularioConciliacion,
  MovimientoPeriodo,
  ResumenMovimientos,
  MetricasLibroMayor,
  OpcionesExportacionLibroMayor,
  BalanceComprobacion
} from '../types/libro-mayor.types'

const BASE_URL = '/contabilidad/libro-mayor'

/**
 * Servicio para gestión del libro mayor
 */
class LibroMayorService {
  
  /**
   * Obtiene lista de registros del libro mayor con filtros
   */
  static async obtenerRegistros(
    filtros?: FiltrosLibroMayor
  ): Promise<ApiResponse<PaginatedResponse<LibroMayor>>> {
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
      
      const response = await api.get<ApiResponse<PaginatedResponse<LibroMayor>>>(url)
      return response.data
    } catch (error) {
      logger.error('Error al obtener libro mayor:', error)
      throw error
    }
  }

  /**
   * Obtiene un registro específico del libro mayor
   */
  static async obtenerRegistro(
    registroId: string
  ): Promise<ApiResponse<LibroMayorConPropiedades>> {
    try {
      const response = await api.get<ApiResponse<LibroMayorConPropiedades>>(
        `${BASE_URL}/${registroId}/`
      )
      return response.data
    } catch (error) {
      logger.error('Error al obtener registro del libro mayor:', error)
      throw error
    }
  }

  /**
   * Concilia una cuenta del libro mayor
   */
  static async conciliarCuenta(
    registroId: string,
    datos: FormularioConciliacion
  ): Promise<ApiResponse<LibroMayor>> {
    try {
      const response = await api.post<ApiResponse<LibroMayor>>(
        `${BASE_URL}/${registroId}/conciliar/`,
        datos
      )
      return response.data
    } catch (error) {
      logger.error('Error al conciliar cuenta:', error)
      throw error
    }
  }

  /**
   * Obtiene movimientos de una cuenta en un período
   */
  static async obtenerMovimientos(
    cuentaId: string,
    periodoId: string
  ): Promise<ApiResponse<MovimientoPeriodo[]>> {
    try {
      const response = await api.get<ApiResponse<MovimientoPeriodo[]>>(
        `${BASE_URL}/movimientos/?cuenta=${cuentaId}&periodo=${periodoId}`
      )
      return response.data
    } catch (error) {
      logger.error('Error al obtener movimientos:', error)
      throw error
    }
  }

  /**
   * Obtiene resumen de movimientos
   */
  static async obtenerResumenMovimientos(
    cuentaId: string,
    periodoId: string
  ): Promise<ApiResponse<ResumenMovimientos>> {
    try {
      const response = await api.get<ApiResponse<ResumenMovimientos>>(
        `${BASE_URL}/resumen-movimientos/?cuenta=${cuentaId}&periodo=${periodoId}`
      )
      return response.data
    } catch (error) {
      logger.error('Error al obtener resumen de movimientos:', error)
      throw error
    }
  }

  /**
   * Obtiene métricas del libro mayor
   */
  static async obtenerMetricas(): Promise<ApiResponse<MetricasLibroMayor>> {
    try {
      const response = await api.get<ApiResponse<MetricasLibroMayor>>(
        `${BASE_URL}/metricas/`
      )
      return response.data
    } catch (error) {
      logger.error('Error al obtener métricas del libro mayor:', error)
      throw error
    }
  }

  /**
   * Exporta el libro mayor
   */
  static async exportarLibroMayor(
    opciones: OpcionesExportacionLibroMayor
  ): Promise<Blob> {
    try {
      const response = await api.post(
        `${BASE_URL}/exportar/`,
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
        `libro_mayor_${getTodayISO()}.${opciones.formato}`
      )
      document.body.appendChild(link)
      link.click()
      link.remove()
      window.URL.revokeObjectURL(url)
      
      return response.data
    } catch (error) {
      logger.error('Error al exportar libro mayor:', error)
      throw error
    }
  }

  /**
   * Genera balance de comprobación
   */
  static async generarBalanceComprobacion(
    periodoId: string
  ): Promise<ApiResponse<BalanceComprobacion>> {
    try {
      const response = await api.post<ApiResponse<BalanceComprobacion>>(
        `${BASE_URL}/balance-comprobacion/`,
        { periodo: periodoId }
      )
      return response.data
    } catch (error) {
      logger.error('Error al generar balance de comprobación:', error)
      throw error
    }
  }
}

export default LibroMayorService