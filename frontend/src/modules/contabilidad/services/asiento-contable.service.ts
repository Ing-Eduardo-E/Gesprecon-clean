/**
 * Servicio para Asientos Contables
 */

import api from '@/services/api'
import { getTodayISO } from '@/utils/dateUtils'
import type {
  ApiResponse,
  PaginatedResponse
} from '../types/contabilidad.types'
import type {
import { logger } from '@/utils/logger'
  AsientoContable,
  AsientoContableConPropiedades,
  DetalleAsiento,
  FiltrosAsientosContables,
  FormularioAsientoContable,
  FormularioDetalleAsiento,
  ResultadoValidacionAsiento,
  ResumenAsientosPeriodo,
  MetricasAsientosContables,
  OpcionesExportacionAsientos
} from '../types/asiento-contable.types'

const BASE_URL = '/contabilidad/comprobantes'

/**
 * Servicio para gestión de asientos contables
 */
class AsientoContableService {

  /**
   * Obtiene lista de asientos contables con filtros
   */
  static async obtenerAsientos(
    filtros?: FiltrosAsientosContables
  ): Promise<ApiResponse<PaginatedResponse<AsientoContable>>> {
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

      const response = await api.get<ApiResponse<PaginatedResponse<AsientoContable>>>(url)
      return response.data
    } catch (error) {
      logger.error('Error al obtener asientos contables:', error)
      throw error
    }
  }

  /**
   * Obtiene un asiento contable específico
   */
  static async obtenerAsiento(
    asientoId: string
  ): Promise<ApiResponse<AsientoContableConPropiedades>> {
    try {
      const response = await api.get<ApiResponse<AsientoContableConPropiedades>>(
        `${BASE_URL}/${asientoId}/`
      )
      return response.data
    } catch (error) {
      logger.error('Error al obtener asiento contable:', error)
      throw error
    }
  }

  /**
   * Crea un nuevo asiento contable
   */
  static async crearAsiento(
    datos: FormularioAsientoContable
  ): Promise<ApiResponse<AsientoContable>> {
    try {
      const response = await api.post<ApiResponse<AsientoContable>>(
        `${BASE_URL}/`,
        datos
      )
      return response.data
    } catch (error) {
      logger.error('Error al crear asiento contable:', error)
      throw error
    }
  }

  /**
   * Actualiza un asiento contable existente
   */
  static async actualizarAsiento(
    asientoId: string,
    datos: Partial<FormularioAsientoContable>
  ): Promise<ApiResponse<AsientoContable>> {
    try {
      const response = await api.put<ApiResponse<AsientoContable>>(
        `${BASE_URL}/${asientoId}/editar/`,
        datos
      )
      return response.data
    } catch (error) {
      logger.error('Error al actualizar asiento contable:', error)
      throw error
    }
  }

  /**
   * Aprueba un asiento contable
   */
  static async aprobarAsiento(
    asientoId: string,
    comentarios?: string
  ): Promise<ApiResponse<AsientoContable>> {
    try {
      const response = await api.post<ApiResponse<AsientoContable>>(
        `${BASE_URL}/${asientoId}/aprobar/`,
        { comentarios }
      )
      return response.data
    } catch (error) {
      logger.error('Error al aprobar asiento contable:', error)
      throw error
    }
  }

  /**
   * Contabiliza un asiento contable
   */
  static async contabilizarAsiento(
    asientoId: string
  ): Promise<ApiResponse<AsientoContable>> {
    try {
      const response = await api.post<ApiResponse<AsientoContable>>(
        `${BASE_URL}/${asientoId}/contabilizar/`
      )
      return response.data
    } catch (error) {
      logger.error('Error al contabilizar asiento contable:', error)
      throw error
    }
  }

  /**
   * Anula un asiento contable
   */
  static async anularAsiento(
    asientoId: string,
    motivo: string
  ): Promise<ApiResponse<AsientoContable>> {
    try {
      const response = await api.post<ApiResponse<AsientoContable>>(
        `${BASE_URL}/${asientoId}/anular/`,
        { motivo }
      )
      return response.data
    } catch (error) {
      logger.error('Error al anular asiento contable:', error)
      throw error
    }
  }

  /**
   * Elimina un asiento contable (solo si está en borrador)
   */
  static async eliminarAsiento(
    asientoId: string
  ): Promise<ApiResponse<void>> {
    try {
      const response = await api.delete<ApiResponse<void>>(
        `${BASE_URL}/${asientoId}/`
      )
      return response.data
    } catch (error) {
      logger.error('Error al eliminar asiento contable:', error)
      throw error
    }
  }

  /**
   * Valida un asiento contable antes de guardarlo
   */
  static async validarAsiento(
    datos: FormularioAsientoContable
  ): Promise<ApiResponse<ResultadoValidacionAsiento>> {
    try {
      const response = await api.post<ApiResponse<ResultadoValidacionAsiento>>(
        `${BASE_URL}/validar/`,
        datos
      )
      return response.data
    } catch (error) {
      logger.error('Error al validar asiento contable:', error)
      throw error
    }
  }

  /**
   * Obtiene el resumen de asientos de un período
   */
  static async obtenerResumenPeriodo(
    periodoId: string
  ): Promise<ApiResponse<ResumenAsientosPeriodo>> {
    try {
      const response = await api.get<ApiResponse<ResumenAsientosPeriodo>>(
        `${BASE_URL}/resumen/${periodoId}/`
      )
      return response.data
    } catch (error) {
      logger.error('Error al obtener resumen del período:', error)
      throw error
    }
  }

  /**
   * Obtiene métricas de asientos contables
   */
  static async obtenerMetricas(): Promise<ApiResponse<MetricasAsientosContables>> {
    try {
      const response = await api.get<ApiResponse<MetricasAsientosContables>>(
        `${BASE_URL}/metricas/`
      )
      return response.data
    } catch (error) {
      logger.error('Error al obtener métricas de asientos:', error)
      throw error
    }
  }

  /**
   * Exporta asientos contables
   */
  static async exportarAsientos(
    opciones: OpcionesExportacionAsientos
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
        `asientos_contables_${getTodayISO()}.${opciones.formato}`
      )
      document.body.appendChild(link)
      link.click()
      link.remove()
      window.URL.revokeObjectURL(url)

      return response.data
    } catch (error) {
      logger.error('Error al exportar asientos contables:', error)
      throw error
    }
  }

  /**
   * Obtiene detalles de un asiento contable
   */
  static async obtenerDetallesAsiento(
    asientoId: string
  ): Promise<ApiResponse<DetalleAsiento[]>> {
    try {
      const response = await api.get<ApiResponse<DetalleAsiento[]>>(
        `${BASE_URL}/${asientoId}/detalles/`
      )
      return response.data
    } catch (error) {
      logger.error('Error al obtener detalles del asiento:', error)
      throw error
    }
  }

  /**
   * Agrega un detalle a un asiento contable
   */
  static async agregarDetalle(
    asientoId: string,
    detalle: FormularioDetalleAsiento
  ): Promise<ApiResponse<DetalleAsiento>> {
    try {
      const response = await api.post<ApiResponse<DetalleAsiento>>(
        `${BASE_URL}/${asientoId}/detalles/`,
        detalle
      )
      return response.data
    } catch (error) {
      logger.error('Error al agregar detalle al asiento:', error)
      throw error
    }
  }

  /**
   * Actualiza un detalle de un asiento contable
   */
  static async actualizarDetalle(
    asientoId: string,
    detalleId: string,
    detalle: Partial<FormularioDetalleAsiento>
  ): Promise<ApiResponse<DetalleAsiento>> {
    try {
      const response = await api.put<ApiResponse<DetalleAsiento>>(
        `${BASE_URL}/${asientoId}/detalles/${detalleId}/`,
        detalle
      )
      return response.data
    } catch (error) {
      logger.error('Error al actualizar detalle del asiento:', error)
      throw error
    }
  }

  /**
   * Elimina un detalle de un asiento contable
   */
  static async eliminarDetalle(
    asientoId: string,
    detalleId: string
  ): Promise<ApiResponse<void>> {
    try {
      const response = await api.delete<ApiResponse<void>>(
        `${BASE_URL}/${asientoId}/detalles/${detalleId}/`
      )
      return response.data
    } catch (error) {
      logger.error('Error al eliminar detalle del asiento:', error)
      throw error
    }
  }

  /**
   * Genera el siguiente número de asiento
   */
  static async generarSiguienteNumero(
    periodoId: string,
    tipoAsiento: string
  ): Promise<ApiResponse<{ numero: string }>> {
    try {
      const response = await api.get<ApiResponse<{ numero: string }>>(
        `${BASE_URL}/siguiente-numero/?periodo=${periodoId}&tipo=${tipoAsiento}`
      )
      return response.data
    } catch (error) {
      logger.error('Error al generar siguiente número de asiento:', error)
      throw error
    }
  }

  /**
   * Duplica un asiento contable
   */
  static async duplicarAsiento(
    asientoId: string,
    nuevaFecha?: string,
    nuevaDescripcion?: string
  ): Promise<ApiResponse<AsientoContable>> {
    try {
      const response = await api.post<ApiResponse<AsientoContable>>(
        `${BASE_URL}/${asientoId}/duplicar/`,
        {
          nueva_fecha: nuevaFecha,
          nueva_descripcion: nuevaDescripcion
        }
      )
      return response.data
    } catch (error) {
      logger.error('Error al duplicar asiento contable:', error)
      throw error
    }
  }

  /**
   * Construye URL con filtros
   */
  static buildUrlWithFilters(
    baseUrl: string,
    filtros?: FiltrosAsientosContables
  ): string {
    if (!filtros) return baseUrl

    const params = new URLSearchParams()

    Object.entries(filtros).forEach(([key, value]) => {
      if (value !== undefined && value !== null && value !== '') {
        params.append(key, String(value))
      }
    })

    const queryString = params.toString()
    return queryString ? `${baseUrl}?${queryString}` : baseUrl
  }

  /**
   * Maneja errores de API de forma estandarizada
   */
  static handleApiError(error: unknown): string {
    if (error && typeof error === 'object' && 'response' in error) {
      const apiError = error as { response?: { data?: { message?: string } } }
      return apiError.response?.data?.message || 'Error desconocido'
    }
    return 'Error al procesar la solicitud de asiento contable'
  }
}

export default AsientoContableService