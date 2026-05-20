/**
 * Servicio para reportes presupuestales
 * API independiente para generar reportes oficiales
 */

import api from '@/services/api'
import { getTodayISO } from '@/utils/dateUtils'
import { logger } from '@/utils/logger'
import type {
  SolicitudReporte,
  HistorialReporte,
  TipoReporteDisponible,
  FormatoDisponible
} from '../types/reportes.types'

export class ReportesPresupuestalesService {
  private static baseURL = 'presupuestal/reportes'

  /**
   * Generar reporte presupuestal (Excel o PDF)
   */
  static async generarReporte(solicitud: SolicitudReporte): Promise<Blob> {
    const url = `${this.baseURL}/presupuestales/modificaciones/`
    logger.debug('📡 Llamando a:', url)
    logger.debug('📦 Body:', solicitud)
    
    const response = await api.post(url, solicitud, {
      responseType: 'blob'
    })
    
    logger.debug('✅ Response status:', response.status)
    logger.debug('✅ Response headers:', response.headers)
    
    return response.data
  }

  /**
   * Generar reporte específico de modificaciones presupuestales
   */
  static async generarReporteModificaciones(
    vigenciaFiscal: number,
    mesHasta?: number,
    formatoExportacion: string = 'excel_contraloria'
  ): Promise<Blob> {
    const solicitud = {
      tipo_reporte: 'modificaciones_ingresos',
      vigencia_fiscal: vigenciaFiscal,
      formato_exportacion: formatoExportacion,
      parametros: {
        mes_hasta: mesHasta || 12
      }
    }

    const response = await api.post(
      `${this.baseURL}/presupuestales/modificaciones/`,
      solicitud,
      { responseType: 'blob' }
    )
    return response.data
  }

  /**
   * Obtener preview del reporte sin generar archivo
   */
  static async obtenerPreviewModificaciones(
    vigenciaFiscal: number,
    mesHasta?: number,
    tipoPresupuesto: string = 'INGRESO'
  ): Promise<Array<Record<string, unknown>>> {
    const params = new URLSearchParams()
    params.append('vigencia_fiscal', vigenciaFiscal.toString())
    
    // Determinar tipo de reporte según tipo de presupuesto
    const tipoReporte = tipoPresupuesto === 'GASTO' ? 'modificaciones_gastos' : 'modificaciones_ingresos'
    params.append('tipo_reporte', tipoReporte)
    
    if (mesHasta) {
      params.append('mes_hasta', mesHasta.toString())
    }

    const response = await api.get(
      `${this.baseURL}/presupuestales/preview/?${params}`
    )
    return response.data.datos || response.data
  }

  /**
   * Obtener tipos de reportes disponibles
   */
  static async obtenerTiposDisponibles(): Promise<TipoReporteDisponible[]> {
    const response = await api.get(`${this.baseURL}/tipos-disponibles/`)
    return response.data
  }

  /**
   * Obtener formatos de exportación disponibles
   */
  static async obtenerFormatosDisponibles(): Promise<FormatoDisponible[]> {
    const response = await api.get(`${this.baseURL}/formatos-disponibles/`)
    return response.data
  }

  /**
   * Validar parámetros para un tipo de reporte
   */
  static async validarParametros(
    tipoReporte: string,
    parametros: Record<string, unknown>
  ): Promise<{ valido: boolean; errores?: string[] }> {
    const response = await api.post(`${this.baseURL}/validar-parametros/`, {
      tipo_reporte: tipoReporte,
      parametros
    })
    return response.data
  }

  /**
   * Obtener historial de reportes generados
   */
  static async obtenerHistorial(
    page: number = 1,
    pageSize: number = 10
  ): Promise<{ results: HistorialReporte[]; count: number }> {
    const params = new URLSearchParams()
    params.append('page', page.toString())
    params.append('page_size', pageSize.toString())

    const response = await api.get(`${this.baseURL}/historial/?${params}`)
    return response.data
  }

  /**
   * Descargar reporte previamente generado
   */
  static async descargarReporte(historialId: number): Promise<Blob> {
    const response = await api.get(
      `${this.baseURL}/descargar/${historialId}/`,
      { responseType: 'blob' }
    )
    return response.data
  }

  /**
   * Generar nombre de archivo para descarga
   */
  static generarNombreArchivo(
    tipoReporte: string,
    vigenciaFiscal: number,
    mesHasta?: number,
    extension: string = 'xlsx'
  ): string {
    const fecha = getTodayISO()
    const mes = mesHasta ? `_mes${mesHasta}` : ''
    
    return `${tipoReporte}_${vigenciaFiscal}${mes}_${fecha}.${extension}`
  }
}

export default ReportesPresupuestalesService