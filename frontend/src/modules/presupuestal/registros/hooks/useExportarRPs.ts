/**
 * Hook para exportar Registros Presupuestales a Excel
 * Formato según estructura de la Contraloría General de la República
 */

import { useCallback } from 'react'
import * as XLSX from 'xlsx'
import { saveAs } from 'file-saver'
import type { RP } from '../types/rp.types'
import { toast } from 'sonner'
import { getTodayISO } from '@/utils/dateUtils'
import { logger } from '@/utils/logger'

/** Formatea fecha para Excel: DD/MM/AAAA */
const formatearFechaExcel = (fecha: string): string => {
  if (!fecha) return ''
  const fechaObj = new Date(fecha)
  const dia = fechaObj.getDate().toString().padStart(2, '0')
  const mes = (fechaObj.getMonth() + 1).toString().padStart(2, '0')
  const año = fechaObj.getFullYear()
  return `${dia}/${mes}/${año}`
}

/** Determina el nombre del mes a partir de una fecha */
const MESES = [
  'ENERO', 'FEBRERO', 'MARZO', 'ABRIL', 'MAYO', 'JUNIO',
  'JULIO', 'AGOSTO', 'SEPTIEMBRE', 'OCTUBRE', 'NOVIEMBRE', 'DICIEMBRE',
] as const

const determinarMesPeriodo = (fecha: string): string => {
  if (!fecha) return ''
  return MESES[new Date(fecha).getMonth()]
}

/** Encabezados de las columnas del reporte */
const ENCABEZADOS_CONTRALORIA = [
  'CODIGO RUBRO PRESUPUESTAL',
  'NOMBRE RUBRO PRESUPUESTAL',
  'NUMERO DEL CDP',
  'FECHA DEL CDP',
  'NUMERO DEL RP',
  'ULTIMO MES DEL PERIODO REPORTADO',
  'VALOR DEL CDP',
  'FECHA DE REGISTRO PRESUPUESTAL',
  'VALOR DEL REGISTRO PRESUPUESTAL',
  'BENEFICIARIO',
  'CEDULA O NIT',
  'DETALLE DEL COMPROMISO',
] as const

/** Anchos de columna del reporte */
const ANCHOS_COLUMNAS = [
  { width: 25 }, { width: 40 }, { width: 15 }, { width: 12 },
  { width: 15 }, { width: 15 }, { width: 15 }, { width: 15 },
  { width: 15 }, { width: 35 }, { width: 15 }, { width: 50 },
]

/**
 * Genera las filas de Excel para un RP individual
 */
function generarFilasRP(rp: RP): (string | number)[][] {
  const cdpNumero = rp.cdp_numero || ''
  const cdpFecha = rp.cdp_fecha_expedicion || ''
  const fechaRP = rp.fecha_expedicion || rp.created_at || ''
  const primerCDP = rp.cdp

  // Prioridad 1: Usar detalles del RP directamente
  if (rp.detalles_rubro && rp.detalles_rubro.length > 0) {
    return rp.detalles_rubro.map(detalle => [
      detalle.rubro_codigo || '',
      detalle.rubro_nombre || '',
      cdpNumero,
      formatearFechaExcel(cdpFecha),
      rp.numero_rp || '',
      determinarMesPeriodo(fechaRP),
      Number(detalle.valor || 0),
      formatearFechaExcel(fechaRP),
      Number(detalle.valor || 0),
      rp.beneficiario_nombre || '',
      rp.beneficiario_documento || '',
      rp.objeto_contractual || '',
    ])
  }

  // Prioridad 2: Fallback a detalles del CDP multirrubro
  if (primerCDP?.es_multirrubro && primerCDP?.detalles && primerCDP.detalles.length > 1) {
    const detalles = primerCDP.detalles as Array<{ rubro_codigo?: string; rubro_nombre?: string; valor?: number }>
    return detalles.map(detalle => [
      detalle.rubro_codigo || '',
      detalle.rubro_nombre || '',
      cdpNumero,
      formatearFechaExcel(cdpFecha),
      rp.numero_rp || '',
      determinarMesPeriodo(fechaRP),
      Number(detalle.valor || 0),
      formatearFechaExcel(fechaRP),
      Number(rp.valor_contrato || 0),
      rp.beneficiario_nombre || '',
      rp.beneficiario_documento || '',
      rp.objeto_contractual || '',
    ])
  }

  // Prioridad 3: CDP simple (un solo rubro)
  return [[
    primerCDP?.rubro_presupuestal_codigo || primerCDP?.rubro_codigo_completo || '',
    primerCDP?.rubro_presupuestal_nombre || '',
    cdpNumero,
    formatearFechaExcel(cdpFecha),
    rp.numero_rp || '',
    determinarMesPeriodo(fechaRP),
    Number(primerCDP?.valor_solicitado || 0),
    formatearFechaExcel(fechaRP),
    Number(rp.valor_contrato || 0),
    rp.beneficiario_nombre || '',
    rp.beneficiario_documento || '',
    rp.objeto_contractual || '',
  ]]
}

/**
 * Hook que proporciona la funcionalidad de exportar RPs a Excel
 */
export function useExportarRPs(rps: RP[], vigenciaActual?: number) {
  const exportar = useCallback(() => {
    if (rps.length === 0) {
      toast.warning('No hay registros para exportar')
      return
    }

    try {
      const filasExcel: (string | number)[][] = []

      // Encabezados informativos
      filasExcel.push([`REPORTE DE REGISTROS PRESUPUESTALES - VIGENCIA ${vigenciaActual}`])
      filasExcel.push([`FECHA GENERACIÓN: ${formatearFechaExcel(new Date().toISOString())}`])
      filasExcel.push([`TOTAL REGISTROS: ${rps.length}`])
      filasExcel.push([])
      filasExcel.push([...ENCABEZADOS_CONTRALORIA])

      // Generar filas de datos
      for (const rp of rps) {
        const filas = generarFilasRP(rp)
        filasExcel.push(...filas)
      }

      // Calcular totales (filas de datos comienzan en índice 5)
      let totalValorCDPs = 0
      let totalValorRPs = 0
      for (let i = 5; i < filasExcel.length; i++) {
        const fila = filasExcel[i]
        if (Array.isArray(fila) && fila.length > 6) {
          totalValorCDPs += Number(fila[6]) || 0
          totalValorRPs += Number(fila[8]) || 0
        }
      }

      filasExcel.push([])
      filasExcel.push(['', '', '', '', '', 'TOTALES:', totalValorCDPs, '', totalValorRPs, '', '', ''])

      // Crear workbook
      const wb = XLSX.utils.book_new()
      const ws = XLSX.utils.aoa_to_sheet(filasExcel)
      ws['!cols'] = ANCHOS_COLUMNAS
      XLSX.utils.book_append_sheet(wb, ws, `RPs_${vigenciaActual}`)

      // Generar y descargar
      const wbout = XLSX.write(wb, { bookType: 'xlsx', type: 'binary' })
      const buf = new ArrayBuffer(wbout.length)
      const view = new Uint8Array(buf)
      for (let i = 0; i < wbout.length; i++) {
        view[i] = wbout.charCodeAt(i) & 0xFF
      }

      const blob = new Blob([buf], { type: 'application/octet-stream' })
      const nombreArchivo = `Registros_Presupuestales_${vigenciaActual}_${getTodayISO()}.xlsx`
      saveAs(blob, nombreArchivo)

      toast.success('Archivo Excel generado exitosamente')
    } catch (error) {
      logger.error('Error generando Excel de RPs:', error)
      toast.error('Error al generar el archivo Excel')
    }
  }, [rps, vigenciaActual])

  return exportar
}
