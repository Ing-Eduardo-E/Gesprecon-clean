/**
 * Servicio para Reportes Presupuestales
 * 
 * Proporciona métodos para:
 * - Obtener reportes de modificaciones (ingresos y gastos)
 * - Obtener reporte de ejecución de ingresos (recaudos)
 * - Consultar saldo actualizado de un rubro
 * - Verificar disponibilidad presupuestal
 * 
 * Nomenclatura:
 * - M.A. = Meses Anteriores (acumulado)
 * - E.M. = Este Mes/Período
 */
import api from '@/services/api'
import { getTodayISO } from '@/utils/dateUtils'
import type {
import { logger } from '@/utils/logger'
  ReporteModificaciones,
  ReporteEjecucionIngresos,
  ReporteEjecucionGastos,
  ReporteDisponibilidad,
  ReporteMovimientosMensuales,
  ReporteCDPsPorRubro,
  ReporteRPsPorRubro,
  SaldoRubroActualizado,
  VerificacionDisponibilidad,
  TipoReporte
} from '../types/reportes.types'

const BASE_URL = 'presupuestal/reportes'

export const reportesService = {
  /**
   * Obtiene el reporte de modificaciones de ingresos o gastos
   * 
   * Soporta dos modos:
   * 1. Modo separado M.A./E.M.: Envía 4 fechas para obtener datos separados
   * 2. Modo legacy: Envía solo fechaInicio y fechaFin
   * 
   * @param tipo - 'ingresos' o 'gastos'
   * @param vigencia - Año fiscal
   * @param fechaInicioMA - Fecha inicio para Meses Anteriores (desde inicio del año)
   * @param fechaFinMA - Fecha fin para Meses Anteriores (hasta fin del período anterior)
   * @param fechaInicioEM - Fecha inicio para Este Mes/Período
   * @param fechaFinEM - Fecha fin para Este Mes/Período
   */
  async obtenerReporteModificaciones(
    tipo: TipoReporte,
    vigencia: number,
    fechaInicioMA?: string,
    fechaFinMA?: string,
    fechaInicioEM?: string,
    fechaFinEM?: string
  ): Promise<ReporteModificaciones> {
    const endpoint = tipo === 'ingresos'
      ? `${BASE_URL}/modificaciones-ingresos/`
      : `${BASE_URL}/modificaciones-gastos/`

    const params: Record<string, string | number> = { vigencia }

    // Usar parámetros separados M.A./E.M. si están disponibles
    if (fechaInicioMA) params.fecha_ma_inicio = fechaInicioMA
    if (fechaFinMA) params.fecha_ma_fin = fechaFinMA
    if (fechaInicioEM) params.fecha_em_inicio = fechaInicioEM
    if (fechaFinEM) params.fecha_em_fin = fechaFinEM

    const response = await api.get(endpoint, { params })
    return response.data
  },

  /**
   * Obtiene el reporte de ejecución presupuestal de ingresos
   * Incluye modificaciones + recaudos (ejecución) por rubro
   * 
   * @param vigencia - Año fiscal
   * @param fechaInicioMA - Fecha inicio para Meses Anteriores
   * @param fechaFinMA - Fecha fin para Meses Anteriores
   * @param fechaInicioEM - Fecha inicio para Este Mes/Período
   * @param fechaFinEM - Fecha fin para Este Mes/Período
   */
  async obtenerReporteEjecucionIngresos(
    vigencia: number,
    fechaInicioMA?: string,
    fechaFinMA?: string,
    fechaInicioEM?: string,
    fechaFinEM?: string
  ): Promise<ReporteEjecucionIngresos> {
    const params: Record<string, string | number> = { vigencia }

    if (fechaInicioMA) params.fecha_ma_inicio = fechaInicioMA
    if (fechaFinMA) params.fecha_ma_fin = fechaFinMA
    if (fechaInicioEM) params.fecha_em_inicio = fechaInicioEM
    if (fechaFinEM) params.fecha_em_fin = fechaFinEM

    const response = await api.get(`${BASE_URL}/ejecucion-ingresos/`, { params })
    return response.data
  },

  /**
   * Obtiene el saldo actualizado de un rubro específico
   * 
   * IMPORTANTE: Esta función debe ser usada por todos los documentos
   * presupuestales (CDPs, RPs, obligaciones, pagos) para obtener
   * el saldo real considerando todas las modificaciones.
   */
  async obtenerSaldoActualizado(
    rubroId: number,
    vigencia: number
  ): Promise<SaldoRubroActualizado> {
    const response = await api.get(`${BASE_URL}/saldo-rubro/${rubroId}/`, {
      params: { vigencia }
    })
    return response.data
  },

  /**
   * Verifica si hay disponibilidad suficiente para un monto
   * 
   * @param rubroId - ID del rubro
   * @param monto - Monto que se quiere comprometer
   * @param vigencia - Año fiscal
   * @returns Objeto con la verificación de disponibilidad
   */
  async verificarDisponibilidad(
    rubroId: number,
    monto: number,
    vigencia: number
  ): Promise<VerificacionDisponibilidad> {
    const response = await api.get(`${BASE_URL}/verificar-disponibilidad/${rubroId}/`, {
      params: { vigencia, monto }
    })
    return response.data
  },

  /**
   * Exporta el reporte de modificaciones presupuestales a Excel
   * 
   * @param tipo - 'ingresos' o 'gastos'
   * @param vigencia - Año fiscal
   * @param mesHasta - Mes hasta el cual generar el reporte (1-12)
   */
  async exportarExcel(
    tipo: TipoReporte,
    vigencia: number,
    mesHasta: number = 12
  ): Promise<void> {
    logger.debug('🚀 Iniciando exportación a Excel...')
    logger.debug('📋 Parámetros:', { tipo, vigencia, mesHasta })

    try {
      const tipoReporte = tipo === 'ingresos' ? 'modificaciones_ingresos' : 'modificaciones_gastos'

      const response = await api.post(
        `${BASE_URL}/presupuestales/modificaciones/`,
        {
          tipo_reporte: tipoReporte,
          vigencia_fiscal: vigencia,
          formato_exportacion: 'excel_contraloria',
          parametros: {
            mes_hasta: mesHasta
          }
        },
        { responseType: 'blob' }
      )

      logger.debug('✅ Respuesta recibida:', {
        status: response.status,
        size: response.data.size
      })

      // Descargar el archivo
      const url = window.URL.createObjectURL(new Blob([response.data]))
      const link = document.createElement('a')
      link.href = url
      const fecha = getTodayISO()
      link.setAttribute('download', `modificaciones_${tipo}_${vigencia}_${fecha}.xlsx`)
      document.body.appendChild(link)
      link.click()
      link.remove()
      window.URL.revokeObjectURL(url)

      logger.debug('✅ Archivo descargado exitosamente')
    } catch (error) {
      logger.error('❌ Error en exportación:', error)
      throw error
    }
  },

  /**
   * Exporta el reporte de ejecución de ingresos a Excel
   * 
   * @param vigencia - Año fiscal
   * @param mesHasta - Mes hasta el cual generar el reporte (1-12)
   */
  async exportarExcelEjecucion(
    vigencia: number,
    mesHasta: number = 12
  ): Promise<void> {
    logger.debug('🚀 Iniciando exportación de ejecución a Excel...')

    try {
      const response = await api.post(
        `${BASE_URL}/presupuestales/modificaciones/`,
        {
          tipo_reporte: 'ejecucion_ingresos',
          vigencia_fiscal: vigencia,
          formato_exportacion: 'excel_contraloria',
          parametros: {
            mes_hasta: mesHasta
          }
        },
        { responseType: 'blob' }
      )

      // Descargar el archivo
      const url = window.URL.createObjectURL(new Blob([response.data]))
      const link = document.createElement('a')
      link.href = url
      const fecha = getTodayISO()
      link.setAttribute('download', `ejecucion_ingresos_${vigencia}_${fecha}.xlsx`)
      document.body.appendChild(link)
      link.click()
      link.remove()
      window.URL.revokeObjectURL(url)

      logger.debug('✅ Archivo descargado exitosamente')
    } catch (error) {
      logger.error('❌ Error en exportación:', error)
      throw error
    }
  },

  /**
   * Obtiene el reporte de disponibilidad presupuestal de gastos
   * Incluye modificaciones + CDPs certificados + saldo disponible
   * 
   * @param vigencia - Año fiscal
   * @param fechaInicioMA - Fecha inicio para Meses Anteriores
   * @param fechaFinMA - Fecha fin para Meses Anteriores
   * @param fechaInicioEM - Fecha inicio para Este Mes/Período
   * @param fechaFinEM - Fecha fin para Este Mes/Período
   */
  async obtenerReporteDisponibilidad(
    vigencia: number,
    fechaInicioMA?: string,
    fechaFinMA?: string,
    fechaInicioEM?: string,
    fechaFinEM?: string
  ): Promise<ReporteDisponibilidad> {
    const params: Record<string, string | number> = { vigencia }

    if (fechaInicioMA) params.fecha_ma_inicio = fechaInicioMA
    if (fechaFinMA) params.fecha_ma_fin = fechaFinMA
    if (fechaInicioEM) params.fecha_em_inicio = fechaInicioEM
    if (fechaFinEM) params.fecha_em_fin = fechaFinEM

    const response = await api.get(`${BASE_URL}/disponibilidad-presupuestal/`, { params })
    return response.data
  },

  /**
   * Obtiene el reporte de ejecución presupuestal de gastos
   * Incluye: Modificaciones + Compromisos (RPs) + Pagos (PPs) + Saldo por Pagar
   * 
   * @param vigencia - Año fiscal
   * @param fechaInicioMA - Fecha de inicio para Meses Anteriores
   * @param fechaFinMA - Fecha de fin para Meses Anteriores
   * @param fechaInicioEM - Fecha de inicio para Este Mes/Período
   * @param fechaFinEM - Fecha de fin para Este Mes/Período
   */
  async obtenerReporteEjecucionGastos(
    vigencia: number,
    fechaInicioMA?: string,
    fechaFinMA?: string,
    fechaInicioEM?: string,
    fechaFinEM?: string
  ): Promise<ReporteEjecucionGastos> {
    const params: Record<string, string | number> = { vigencia }

    if (fechaInicioMA) params.fecha_ma_inicio = fechaInicioMA
    if (fechaFinMA) params.fecha_ma_fin = fechaFinMA
    if (fechaInicioEM) params.fecha_em_inicio = fechaInicioEM
    if (fechaFinEM) params.fecha_em_fin = fechaFinEM

    const response = await api.get(`${BASE_URL}/ejecucion-gastos/`, { params })
    return response.data
  },

  /**
   * Exporta el reporte de disponibilidad presupuestal a Excel
   * 
   * @param vigencia - Año fiscal
   * @param mesHasta - Mes hasta el cual generar el reporte (1-12)
   */
  async exportarExcelDisponibilidad(
    vigencia: number,
    mesHasta: number = 12
  ): Promise<void> {
    logger.debug('🚀 Iniciando exportación de disponibilidad a Excel...')

    try {
      const response = await api.post(
        `${BASE_URL}/presupuestales/modificaciones/`,
        {
          tipo_reporte: 'disponibilidad_presupuestal',
          vigencia_fiscal: vigencia,
          formato_exportacion: 'excel_contraloria',
          parametros: {
            mes_hasta: mesHasta
          }
        },
        { responseType: 'blob' }
      )

      // Descargar el archivo
      const url = window.URL.createObjectURL(new Blob([response.data]))
      const link = document.createElement('a')
      link.href = url
      const fecha = getTodayISO()
      link.setAttribute('download', `disponibilidad_presupuestal_${vigencia}_${fecha}.xlsx`)
      document.body.appendChild(link)
      link.click()
      link.remove()
      window.URL.revokeObjectURL(url)

      logger.debug('✅ Archivo descargado exitosamente')
    } catch (error) {
      logger.error('❌ Error en exportación:', error)
      throw error
    }
  },

  /**
   * Exporta el reporte de ejecución presupuestal de gastos a Excel
   * 
   * @param vigencia - Año fiscal
   * @param mesHasta - Mes hasta el cual generar el reporte (1-12)
   */
  async exportarExcelEjecucionGastos(
    vigencia: number,
    mesHasta: number = 12
  ): Promise<void> {
    logger.debug('🚀 Iniciando exportación de ejecución de gastos a Excel...')

    try {
      const response = await api.post(
        `${BASE_URL}/presupuestales/modificaciones/`,
        {
          tipo_reporte: 'ejecucion_gastos',
          vigencia_fiscal: vigencia,
          formato_exportacion: 'excel_contraloria',
          parametros: {
            mes_hasta: mesHasta
          }
        },
        { responseType: 'blob' }
      )

      // Descargar el archivo
      const url = window.URL.createObjectURL(new Blob([response.data]))
      const link = document.createElement('a')
      link.href = url
      const fecha = getTodayISO()
      link.setAttribute('download', `ejecucion_gastos_${vigencia}_${fecha}.xlsx`)
      document.body.appendChild(link)
      link.click()
      link.remove()
      window.URL.revokeObjectURL(url)

      logger.debug('✅ Archivo descargado exitosamente')
    } catch (error) {
      logger.error('❌ Error en exportación:', error)
      throw error
    }
  },

  /**
   * Obtiene el reporte de movimientos y saldos mensuales por rubro
   * 
   * @param vigencia - Año fiscal
   * @param fechaInicio - Fecha de inicio del rango (YYYY-MM-DD)
   * @param fechaFin - Fecha de fin del rango (YYYY-MM-DD)
   * @param rubrosIds - Array de IDs de rubros a incluir (opcional, si no se envía incluye todos)
   */
  async obtenerReporteMovimientosMensuales(
    vigencia: number,
    fechaInicio: string,
    fechaFin: string,
    rubrosIds?: number[]
  ): Promise<ReporteMovimientosMensuales> {
    const params: Record<string, string | number | string[]> = {
      vigencia,
      fecha_inicio: fechaInicio,
      fecha_fin: fechaFin
    }

    if (rubrosIds && rubrosIds.length > 0) {
      params.rubros = rubrosIds.join(',')
    }

    const response = await api.get(`${BASE_URL}/movimientos-mensuales/`, { params })
    return response.data
  },

  /**
   * Exporta el reporte de movimientos mensuales a Excel
   * 
   * @param vigencia - Año fiscal
   * @param fechaInicio - Fecha de inicio del rango (YYYY-MM-DD)
   * @param fechaFin - Fecha de fin del rango (YYYY-MM-DD)
   * @param rubrosIds - Array de IDs de rubros a incluir (opcional)
   */
  async exportarExcelMovimientosMensuales(
    vigencia: number,
    fechaInicio: string,
    fechaFin: string,
    rubrosIds?: number[]
  ): Promise<void> {
    try {
      const params: Record<string, string | number> = {
        vigencia,
        fecha_inicio: fechaInicio,
        fecha_fin: fechaFin
      }

      if (rubrosIds && rubrosIds.length > 0) {
        params.rubros = rubrosIds.join(',')
      }

      const response = await api.get(`${BASE_URL}/movimientos-mensuales/exportar-excel/`, {
        params,
        responseType: 'blob'
      })

      // Descargar el archivo
      const url = window.URL.createObjectURL(new Blob([response.data]))
      const link = document.createElement('a')
      link.href = url
      const fecha = getTodayISO()
      link.setAttribute('download', `movimientos_mensuales_${vigencia}_${fecha}.xlsx`)
      document.body.appendChild(link)
      link.click()
      link.remove()
      window.URL.revokeObjectURL(url)

      logger.debug('✅ Archivo Excel descargado exitosamente')
    } catch (error) {
      logger.error('❌ Error en exportación Excel:', error)
      throw error
    }
  },

  /**
   * Exporta el reporte de movimientos mensuales a PDF
   * 
   * @param vigencia - Año fiscal
   * @param fechaInicio - Fecha de inicio del rango (YYYY-MM-DD)
   * @param fechaFin - Fecha de fin del rango (YYYY-MM-DD)
   * @param rubrosIds - Array de IDs de rubros a incluir (opcional)
   */
  async exportarPDFMovimientosMensuales(
    vigencia: number,
    fechaInicio: string,
    fechaFin: string,
    rubrosIds?: number[]
  ): Promise<void> {
    try {
      const params: Record<string, string | number> = {
        vigencia,
        fecha_inicio: fechaInicio,
        fecha_fin: fechaFin
      }

      if (rubrosIds && rubrosIds.length > 0) {
        params.rubros = rubrosIds.join(',')
      }

      const response = await api.get(`${BASE_URL}/movimientos-mensuales/exportar-pdf/`, {
        params,
        responseType: 'blob'
      })

      // Descargar el archivo
      const url = window.URL.createObjectURL(new Blob([response.data]))
      const link = document.createElement('a')
      link.href = url
      const fecha = getTodayISO()
      link.setAttribute('download', `movimientos_mensuales_${vigencia}_${fecha}.pdf`)
      document.body.appendChild(link)
      link.click()
      link.remove()
      window.URL.revokeObjectURL(url)

      logger.debug('✅ Archivo PDF descargado exitosamente')
    } catch (error) {
      logger.error('❌ Error en exportación PDF:', error)
      throw error
    }
  },

  /**
   * Obtiene el reporte de CDPs por rubro
   * 
   * @param rubroId - ID del rubro presupuestal
   * @param vigencia - Año fiscal
   * @param estado - Filtro por estado (opcional)
   * @param fechaDesde - Fecha inicio (opcional, formato YYYY-MM-DD)
   * @param fechaHasta - Fecha fin (opcional, formato YYYY-MM-DD)
   */
  async obtenerReporteCDPsPorRubro(
    rubroId: number,
    vigencia: number,
    estado?: string,
    fechaDesde?: string,
    fechaHasta?: string
  ): Promise<ReporteCDPsPorRubro> {
    const params: Record<string, string | number> = {
      rubro_id: rubroId,
      vigencia
    }

    if (estado) params.estado = estado
    if (fechaDesde) params.fecha_desde = fechaDesde
    if (fechaHasta) params.fecha_hasta = fechaHasta

    const response = await api.get(`${BASE_URL}/cdps-por-rubro/`, { params })
    return response.data
  },

  /**
   * Exporta el reporte de CDPs por rubro a Excel
   * 
   * @param rubroId - ID del rubro presupuestal
   * @param vigencia - Año fiscal
   * @param estado - Filtro por estado (opcional)
   * @param fechaDesde - Fecha inicio (opcional)
   * @param fechaHasta - Fecha fin (opcional)
   */
  async exportarCDPsPorRubroExcel(
    rubroId: number,
    vigencia: number,
    estado?: string,
    fechaDesde?: string,
    fechaHasta?: string
  ): Promise<void> {
    try {
      const params: Record<string, string | number> = {
        rubro_id: rubroId,
        vigencia,
        formato: 'excel'
      }

      if (estado) params.estado = estado
      if (fechaDesde) params.fecha_desde = fechaDesde
      if (fechaHasta) params.fecha_hasta = fechaHasta

      const response = await api.get(`${BASE_URL}/cdps-por-rubro/exportar/`, {
        params,
        responseType: 'blob'
      })

      // Descargar el archivo
      const url = window.URL.createObjectURL(new Blob([response.data]))
      const link = document.createElement('a')
      link.href = url
      const fecha = getTodayISO()
      link.setAttribute('download', `cdps_rubro_${rubroId}_${vigencia}_${fecha}.xlsx`)
      document.body.appendChild(link)
      link.click()
      link.remove()
      window.URL.revokeObjectURL(url)

      logger.debug('✅ Archivo Excel descargado exitosamente')
    } catch (error) {
      logger.error('❌ Error en exportación Excel:', error)
      throw error
    }
  },

  /**
   * Obtiene el reporte de RPs por rubro
   * 
   * @param rubroId - ID del rubro presupuestal
   * @param vigencia - Año fiscal
   * @param estado - Filtro por estado (opcional)
   * @param tipoContrato - Filtro por tipo de contrato (opcional)
   * @param fechaDesde - Fecha inicio (opcional, formato YYYY-MM-DD)
   * @param fechaHasta - Fecha fin (opcional, formato YYYY-MM-DD)
   */
  async obtenerReporteRPsPorRubro(
    rubroId: number,
    vigencia: number,
    estado?: string,
    tipoContrato?: string,
    fechaDesde?: string,
    fechaHasta?: string
  ): Promise<ReporteRPsPorRubro> {
    const params: Record<string, string | number> = {
      rubro_id: rubroId,
      vigencia
    }

    if (estado) params.estado = estado
    if (tipoContrato) params.tipo_contrato = tipoContrato
    if (fechaDesde) params.fecha_desde = fechaDesde
    if (fechaHasta) params.fecha_hasta = fechaHasta

    const response = await api.get(`${BASE_URL}/rps-por-rubro/`, { params })
    return response.data
  },

  /**
   * Exporta el reporte de RPs por rubro a Excel
   * 
   * @param rubroId - ID del rubro presupuestal
   * @param vigencia - Año fiscal
   * @param estado - Filtro por estado (opcional)
   * @param tipoContrato - Filtro por tipo de contrato (opcional)
   * @param fechaDesde - Fecha inicio (opcional)
   * @param fechaHasta - Fecha fin (opcional)
   */
  async exportarRPsPorRubroExcel(
    rubroId: number,
    vigencia: number,
    estado?: string,
    tipoContrato?: string,
    fechaDesde?: string,
    fechaHasta?: string
  ): Promise<void> {
    try {
      const params: Record<string, string | number> = {
        rubro_id: rubroId,
        vigencia,
        formato: 'excel'
      }

      if (estado) params.estado = estado
      if (tipoContrato) params.tipo_contrato = tipoContrato
      if (fechaDesde) params.fecha_desde = fechaDesde
      if (fechaHasta) params.fecha_hasta = fechaHasta

      const response = await api.get(`${BASE_URL}/rps-por-rubro/exportar/`, {
        params,
        responseType: 'blob'
      })

      // Descargar el archivo
      const url = window.URL.createObjectURL(new Blob([response.data]))
      const link = document.createElement('a')
      link.href = url
      const fecha = getTodayISO()
      link.setAttribute('download', `rps_rubro_${rubroId}_${vigencia}_${fecha}.xlsx`)
      document.body.appendChild(link)
      link.click()
      link.remove()
      window.URL.revokeObjectURL(url)

      logger.debug('✅ Archivo Excel de RPs descargado exitosamente')
    } catch (error) {
      logger.error('❌ Error en exportación Excel de RPs:', error)
      throw error
    }
  }
}

export default reportesService
