/**
 * Servicio para Períodos Contables
 */

import api from '@/services/api'
import { logger } from '@/utils/logger'
import type {
  ApiResponse,
  PaginatedResponse
} from '../types/contabilidad.types'
import type {
  PeriodoContable,
  PeriodoContableConPropiedades,
  FiltrosPeriodosContables,
  FormularioPeriodoContable,
  MetricasPeriodosContables
} from '../types/periodo-contable.types'

const BASE_URL = '/contabilidad/periodos'

/**
 * Servicio para gestión de períodos contables
 */
class PeriodoContableService {
  
  /**
   * Obtiene lista de períodos con filtros
   */
  static async obtenerPeriodos(
    filtros?: FiltrosPeriodosContables
  ): Promise<ApiResponse<PaginatedResponse<PeriodoContable>>> {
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
      
      const response = await api.get<ApiResponse<PaginatedResponse<PeriodoContable>>>(url)
      return response.data
    } catch (error) {
      logger.error('Error al obtener períodos contables:', error)
      throw error
    }
  }

  /**
   * Obtiene un período específico
   */
  static async obtenerPeriodo(
    periodoId: string
  ): Promise<ApiResponse<PeriodoContableConPropiedades>> {
    try {
      const response = await api.get<ApiResponse<PeriodoContableConPropiedades>>(
        `${BASE_URL}/${periodoId}/`
      )
      return response.data
    } catch (error) {
      logger.error('Error al obtener período contable:', error)
      throw error
    }
  }

  /**
   * Crea un nuevo período contable
   */
  static async crearPeriodo(
    datos: FormularioPeriodoContable
  ): Promise<ApiResponse<PeriodoContable>> {
    try {
      const response = await api.post<ApiResponse<PeriodoContable>>(
        `${BASE_URL}/`,
        datos
      )
      return response.data
    } catch (error) {
      logger.error('Error al crear período contable:', error)
      throw error
    }
  }

  /**
   * Abre un período contable
   */
  static async abrirPeriodo(
    periodoId: number | string
  ): Promise<ApiResponse<PeriodoContable>> {
    try {
      const response = await api.post<ApiResponse<PeriodoContable>>(
        `${BASE_URL}/abrir_periodo/`,
        { periodo_id: periodoId }
      )
      return response.data
    } catch (error) {
      logger.error('Error al abrir período contable:', error)
      throw error
    }
  }

  /**
   * Cierra un período contable
   */
  static async cerrarPeriodo(
    periodoId: number | string,
    notas?: string
  ): Promise<ApiResponse<PeriodoContable>> {
    try {
      const response = await api.post<ApiResponse<PeriodoContable>>(
        `${BASE_URL}/cerrar_periodo/`,
        { periodo_id: periodoId, notas_cierre: notas || '' }
      )
      return response.data
    } catch (error) {
      logger.error('Error al cerrar período contable:', error)
      throw error
    }
  }

  /**
   * Obtiene métricas de períodos contables
   */
  static async obtenerMetricas(): Promise<ApiResponse<MetricasPeriodosContables>> {
    try {
      const response = await api.get<ApiResponse<MetricasPeriodosContables>>(
        `${BASE_URL}/metricas/`
      )
      return response.data
    } catch (error) {
      logger.error('Error al obtener métricas de períodos:', error)
      throw error
    }
  }
}

export default PeriodoContableService