/**
 * Servicio de exportación de CDPs
 */

import api from '@/services/api'
import { formatISODate } from '@/utils/dateUtils'
import type { DisponibilidadPresupuestal } from '../types/cdp.types'
import type { ListarCDPsParams } from './cdp.types.service'
import { cdpCrudService } from './cdp.crud.service'
import { logger } from '@/utils/logger'

/**
 * Servicio de exportación CDP
 */
export const cdpExportService = {
  /**
   * Exportar disponibilidades activas a CSV
   */
  async exportarDisponibilidadesActivas(filtros: ListarCDPsParams = {}): Promise<Blob> {
    try {
      logger.debug('📊 Iniciando exportación de disponibilidades activas...')
      
      // Primero intentar obtener los CDPs con los filtros
      const params = {
        ...filtros,
        estado: 'ELABORADO,EXPEDIDO', // Solo estados activos
        page_size: 1000 // Obtener muchos registros para el reporte
      }
      
      logger.debug('📡 Obteniendo CDPs con parámetros:', params)
      const cdps = await cdpCrudService.listarCDPs(params)
      logger.debug('📊 CDPs obtenidos para exportar:', cdps.results.length)
      
      if (cdps.results.length === 0) {
        throw new Error('No hay disponibilidades activas para exportar')
      }
      
      // Generar contenido CSV (ya que no tenemos biblioteca de Excel)
      const csvContent = this.generarCSVDisponibilidades(cdps.results)
      
      // Convertir a Blob
      const blob = new Blob([csvContent], { type: 'text/csv;charset=utf-8;' })
      logger.debug('✅ CSV generado exitosamente')
      
      return blob
      
    } catch (error) {
      logger.error('❌ Error en exportarDisponibilidadesActivas:', error)
      const errorMessage = error instanceof Error ? error.message : 'Error desconocido'
      throw new Error(`Error al generar reporte: ${errorMessage}`)
    }
  },

  /**
   * Generar contenido CSV para disponibilidades activas
   * Maneja CDPs multirrubro creando una fila por cada rubro
   */
  generarCSVDisponibilidades(cdps: DisponibilidadPresupuestal[]): string {
    const headers = [
      'Número de Disponibilidad',
      'Fecha de Disponibilidad', 
      'Código del Rubro',
      'Nombre del Rubro',
      'Valor del Rubro',
      'Valor Total CDP',
      'Objeto de la Disponibilidad',
      'Estado',
      'Tipo'
    ]
    
    const rows: string[][] = []
    
    cdps.forEach(cdp => {
      // Verificar si es multirrubro y tiene detalles
      if (cdp.detalles && cdp.detalles.length > 1) {
        logger.debug(`📊 CDP ${cdp.numero_cdp} es multirrubro con ${cdp.detalles.length} rubros`)
        
        // Crear una fila por cada rubro en el detalle
        cdp.detalles.forEach(detalle => {
          rows.push([
            cdp.numero_cdp || '',
            cdp.fecha_elaboracion ? formatISODate(cdp.fecha_elaboracion) : '',
            detalle.rubro_codigo || '',
            detalle.rubro_nombre || '',
            detalle.valor?.toLocaleString('es-CO') || '0',
            cdp.valor_solicitado?.toLocaleString('es-CO') || '0',
            cdp.objeto_gasto || '',
            cdp.estado || '',
            'MULTIRRUBRO'
          ])
        })
      } else {
        logger.debug(`📊 CDP ${cdp.numero_cdp} es rubro único`)
        
        // CDP de rubro único - crear una sola fila
        rows.push([
          cdp.numero_cdp || '',
          cdp.fecha_elaboracion ? formatISODate(cdp.fecha_elaboracion) : '',
          cdp.rubro_codigo_completo || '',
          cdp.rubro_presupuestal_nombre || '',
          cdp.valor_solicitado?.toLocaleString('es-CO') || '0',
          cdp.valor_solicitado?.toLocaleString('es-CO') || '0',
          cdp.objeto_gasto || '',
          cdp.estado || '',
          'RUBRO ÚNICO'
        ])
      }
    })
    
    logger.debug(`📋 Total filas generadas en CSV: ${rows.length}`)
    
    const csvContent = [
      headers.join(','),
      ...rows.map(row => row.map(cell => `"${cell}"`).join(','))
    ].join('\n')
    
    // Agregar BOM para que Excel reconozca UTF-8
    return '\uFEFF' + csvContent
  },

  /**
   * Generar reporte de CDPs por período
   */
  async generarReportePorPeriodo(
    fechaInicio: string, 
    fechaFin: string,
    formatoSalida: 'csv' | 'json' = 'csv'
  ): Promise<Blob> {
    const params: ListarCDPsParams = {
      fecha_inicio: fechaInicio,
      fecha_fin: fechaFin,
      page_size: 1000
    }
    
    const cdps = await cdpCrudService.listarCDPs(params)
    
    if (formatoSalida === 'json') {
      const jsonContent = JSON.stringify(cdps.results, null, 2)
      return new Blob([jsonContent], { type: 'application/json;charset=utf-8;' })
    } else {
      const csvContent = this.generarCSVDisponibilidades(cdps.results)
      return new Blob([csvContent], { type: 'text/csv;charset=utf-8;' })
    }
  },

  /**
   * Descargar archivo generado
   */
  descargarArchivo(blob: Blob, nombreArchivo: string) {
    const url = window.URL.createObjectURL(blob)
    const link = document.createElement('a')
    link.href = url
    link.download = nombreArchivo
    document.body.appendChild(link)
    link.click()
    document.body.removeChild(link)
    window.URL.revokeObjectURL(url)
  },

  /**
   * Generar nombre de archivo con timestamp
   */
  generarNombreArchivo(prefijo: string, extension: string): string {
    const fechaHora = new Date().toISOString().replace(/[:.]/g, '-').slice(0, -5)
    return `${prefijo}_${fechaHora}.${extension}`
  },

  /**
   * Exportar CDPs activos desde el backend (CSV)
   * Usa el endpoint /api/presupuestal/disponibilidades/exportar-activos/
   */
  async exportarDesdeBackend(vigencia?: number): Promise<Blob> {
    try {
      const params = vigencia ? { vigencia } : {}
      const response = await api.get('presupuestal/disponibilidades/exportar-activos/', {
        params,
        responseType: 'blob'
      })
      return response.data
    } catch (error) {
      logger.error('❌ Error al exportar CDPs desde backend:', error)
      throw error
    }
  },

  /**
   * Descargar plantilla de importación desde el backend
   */
  async descargarPlantillaImportacion(): Promise<Blob> {
    try {
      const response = await api.get('presupuestal/disponibilidades/plantilla-importacion/', {
        responseType: 'blob'
      })
      return response.data
    } catch (error) {
      logger.error('❌ Error al descargar plantilla:', error)
      throw error
    }
  }
}
