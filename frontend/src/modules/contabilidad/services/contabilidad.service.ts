/**
 * Servicio base para el módulo de contabilidad
 */

import api from '@/services/api'
import { getTodayISO } from '@/utils/dateUtils'
import type {
  ApiResponse,
  OpcionesExportacion,
  MetricaContable,
  ResumenPeriodo,
  FiltrosBase,
  TaxonomiaSUI,
  MapeoTaxonomiaSUI,
  ResultadoXBRL
} from '../types/contabilidad.types'
import type {
  ReglaMapeoPUC,
  MapeoPersonalizadoEmpresa,
  ParamsGenerarR414,
  ParamsGenerarIFE,
  CodigoTaxonomia
} from '../types/taxonomia.types'
import type {
import { logger } from '@/utils/logger'
  ParamsCambiosRelevantes,
  DetectarCambiosResponse,
  GenerarCGN2025005Response,
} from '../types/chip-cambios-relevantes.types'

const BASE_URL = '/contabilidad'

/**
 * Servicio base con funcionalidades comunes del módulo de contabilidad
 */
class ContabilidadService {
  /**
   * Obtiene el dashboard principal de contabilidad
   */
  static async getDashboard(): Promise<ApiResponse<{
    metricas: MetricaContable[]
    resumen_periodo_actual: ResumenPeriodo
    actividades_recientes: Array<Record<string, unknown>>
    alertas: Array<Record<string, unknown>>
  }>> {
    try {
      const response = await api.get(`${BASE_URL}/dashboard/`)
      return response.data
    } catch (error) {
      logger.error('Error al obtener dashboard de contabilidad:', error)
      throw error
    }
  }

  /**
   * Obtiene métricas generales del módulo
   */
  static async getMetricas(): Promise<ApiResponse<MetricaContable[]>> {
    try {
      const response = await api.get(`${BASE_URL}/metricas/`)
      return response.data
    } catch (error) {
      logger.error('Error al obtener métricas de contabilidad:', error)
      throw error
    }
  }

  /**
   * Exporta datos del módulo
   */
  static async exportarDatos(
    tipo: string,
    opciones: OpcionesExportacion
  ): Promise<Blob> {
    try {
      const response = await api.post(
        `${BASE_URL}/exportar/`,
        {
          tipo,
          ...opciones
        },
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
        `contabilidad_${tipo}_${getTodayISO()}.${opciones.formato}`
      )
      document.body.appendChild(link)
      link.click()
      link.remove()
      window.URL.revokeObjectURL(url)

      return response.data
    } catch (error) {
      logger.error('Error al exportar datos de contabilidad:', error)
      throw error
    }
  }

  /**
   * Valida datos antes de procesar
   */
  static async validarDatos(
    tipo: string,
    datos: Record<string, unknown>
  ): Promise<ApiResponse<{
    valido: boolean
    errores: string[]
    advertencias: string[]
  }>> {
    try {
      const response = await api.post(`${BASE_URL}/validar/`, {
        tipo,
        datos
      })
      return response.data
    } catch (error) {
      logger.error('Error al validar datos de contabilidad:', error)
      throw error
    }
  }

  /**
   * Obtiene configuración del módulo
   */
  static async getConfiguracion(): Promise<ApiResponse<Record<string, unknown>>> {
    try {
      const response = await api.get(`${BASE_URL}/configuracion/`)
      return response.data
    } catch (error) {
      logger.error('Error al obtener configuración de contabilidad:', error)
      throw error
    }
  }

  /**
   * Actualiza configuración del módulo
   */
  static async actualizarConfiguracion(
    configuracion: Record<string, unknown>
  ): Promise<ApiResponse<Record<string, unknown>>> {
    try {
      const response = await api.put(`${BASE_URL}/configuracion/`, configuracion)
      return response.data
    } catch (error) {
      logger.error('Error al actualizar configuración de contabilidad:', error)
      throw error
    }
  }

  /**
   * Obtiene el resumen de un período específico
   */
  static async getResumenPeriodo(
    periodoId: string
  ): Promise<ApiResponse<ResumenPeriodo>> {
    try {
      const response = await api.get(`${BASE_URL}/resumen-periodo/${periodoId}/`)
      return response.data
    } catch (error) {
      logger.error('Error al obtener resumen del período:', error)
      throw error
    }
  }

  /**
   * Ejecuta procesos automáticos del módulo
   */
  static async ejecutarProcesoAutomatico(
    proceso: string,
    parametros?: Record<string, unknown>
  ): Promise<ApiResponse<{
    proceso_id: string
    estado: string
    mensaje: string
  }>> {
    try {
      const response = await api.post(`${BASE_URL}/procesos-automaticos/`, {
        proceso,
        parametros
      })
      return response.data
    } catch (error) {
      logger.error('Error al ejecutar proceso automático:', error)
      throw error
    }
  }

  /**
   * Obtiene el estado de un proceso automático
   */
  static async getEstadoProceso(
    procesoId: string
  ): Promise<ApiResponse<{
    proceso_id: string
    estado: string
    progreso: number
    mensaje: string
    resultado?: Record<string, unknown>
  }>> {
    try {
      const response = await api.get(`${BASE_URL}/procesos-automaticos/${procesoId}/`)
      return response.data
    } catch (error) {
      logger.error('Error al obtener estado del proceso:', error)
      throw error
    }
  }

  /**
   * Construye URL con filtros
   */
  static buildUrlWithFilters(
    baseUrl: string,
    filtros?: FiltrosBase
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
    return 'Error al procesar la solicitud'
  }

  /**
   * Obtiene la taxonomía SUI (Ej: conceptos R414)
   */
  static async getTaxonomiaSUI(version = 'R414'): Promise<ApiResponse<TaxonomiaSUI[]>> {
    try {
      const response = await api.get(`${BASE_URL}/taxonomia-sui/?version=${version}`)
      return response.data
    } catch (error) {
      logger.error('Error al obtener taxonomía SUI:', error)
      throw error
    }
  }

  /**
   * Obtiene los mapeos de la empresa con la taxonomía SUI
   */
  static async getMapeosSUI(): Promise<ApiResponse<MapeoTaxonomiaSUI[]>> {
    try {
      const response = await api.get(`${BASE_URL}/mapeo-sui/`)
      return response.data
    } catch (error) {
      logger.error('Error al obtener mapeos SUI:', error)
      throw error
    }
  }

  /**
   * Guarda o actualiza un mapeo de taxonomía SUI
   */
  static async salvarMapeoSUI(datos: Partial<MapeoTaxonomiaSUI>): Promise<ApiResponse<MapeoTaxonomiaSUI>> {
    try {
      const method = datos.id ? 'put' : 'post'
      const url = datos.id ? `${BASE_URL}/mapeo-sui/${datos.id}/` : `${BASE_URL}/mapeo-sui/`
      const response = await api[method](url, datos)
      return response.data
    } catch (error) {
      logger.error('Error al salvar mapeo SUI:', error)
      throw error
    }
  }

  /**
   * Genera el informe XBRL (XML) para SUI
   */
  static async generarXBRL(fechaInicio: string, fechaFin: string): Promise<ApiResponse<ResultadoXBRL>> {
    try {
      const response = await api.get(`${BASE_URL}/taxonomia-sui/generar_xbrl/`, {
        params: {
          fecha_inicio: fechaInicio,
          fecha_fin: fechaFin
        }
      })
      return response.data
    } catch (error) {
      logger.error('Error al generar XBRL:', error)
      throw error
    }
  }

  // ────────────────────────────────────────────────────────────────
  // Reglas de Mapeo PUC (nueva taxonomía — ReglaMapeoPUC)
  // ────────────────────────────────────────────────────────────────

  /**
   * Lista todas las reglas de mapeo PUC→Excel para una taxonomía.
   */
  static async getReglasMapeo(
    taxonomia: CodigoTaxonomia = 'R414'
  ): Promise<ReglaMapeoPUC[]> {
    const response = await api.get(`${BASE_URL}/reglas-mapeo/`, {
      params: { taxonomia }
    })
    // DRF con paginación: { count, results } | lista directa
    return response.data.results ?? response.data
  }

  /**
   * Lista personalizaciones de la empresa para una taxonomía.
   */
  static async getPersonalizaciones(
    taxonomia: CodigoTaxonomia = 'R414'
  ): Promise<MapeoPersonalizadoEmpresa[]> {
    const response = await api.get(`${BASE_URL}/mapeo-personalizado/`, {
      params: { taxonomia }
    })
    return response.data.results ?? response.data
  }

  /**
   * Crea o actualiza una personalización por empresa.
   */
  static async salvarPersonalizacion(
    datos: Partial<MapeoPersonalizadoEmpresa>
  ): Promise<MapeoPersonalizadoEmpresa> {
    const method = datos.id ? 'put' : 'post'
    const url = datos.id
      ? `${BASE_URL}/mapeo-personalizado/${datos.id}/`
      : `${BASE_URL}/mapeo-personalizado/`
    const response = await api[method](url, datos)
    return response.data
  }

  /**
   * Genera y descarga el ZIP R414 para XBRL Express.
   * Returns: Blob + nombre sugerido.
   */
  static async generarR414ZIP(
    params: ParamsGenerarR414
  ): Promise<{ blob: Blob; nombre: string }> {
    const response = await api.post(
      `${BASE_URL}/exportacion/sui-r414-zip/`,
      params,
      { responseType: 'blob' }
    )
    const nombre =
      extraerNombreArchivo(response.headers['content-disposition']) ??
      `R414_${params.vigencia}.zip`
    return { blob: response.data, nombre }
  }

  /**
   * Genera y descarga el ZIP IFE Trimestral para XBRL Express.
   */
  static async generarIFEZIP(
    params: ParamsGenerarIFE
  ): Promise<{ blob: Blob; nombre: string }> {
    const response = await api.post(
      `${BASE_URL}/exportacion/sui-ife-zip/`,
      params,
      { responseType: 'blob' }
    )
    const nombre =
      extraerNombreArchivo(response.headers['content-disposition']) ??
      `IFE_Q${params.trimestre}_${params.vigencia}.zip`
    return { blob: response.data, nombre }
  }

  static async detectarCambiosRelevantes(
    params: ParamsCambiosRelevantes
  ): Promise<DetectarCambiosResponse> {
    const response = await api.post(
      `${BASE_URL}/exportacion/detectar-cambios-relevantes/`,
      params
    )
    return response.data
  }

  static async generarCGN2025005(
    params: ParamsCambiosRelevantes
  ): Promise<GenerarCGN2025005Response> {
    const response = await api.post(
      `${BASE_URL}/exportacion/chip-cambios-relevantes/`,
      params
    )
    return response.data
  }
}

/**
 * Extrae el nombre del archivo del header `Content-Disposition`.
 */
function extraerNombreArchivo(header: string | undefined): string | null {
  if (!header) return null
  const match = header.match(/filename="?([^";]+)"?/i)
  return match ? match[1] : null
}

/**
 * Dispara descarga de un Blob con el nombre dado.
 */
export function descargarBlob(blob: Blob, nombre: string): void {
  const url = window.URL.createObjectURL(blob)
  const a = document.createElement('a')
  a.href = url
  a.download = nombre
  document.body.appendChild(a)
  a.click()
  document.body.removeChild(a)
  window.URL.revokeObjectURL(url)
}

export default ContabilidadService