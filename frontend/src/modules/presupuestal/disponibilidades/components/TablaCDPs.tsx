import React, { memo } from 'react'
import { Card, CardContent } from '@/components/ui/card'
import * as XLSX from 'xlsx'
import { saveAs } from 'file-saver'
import type { DisponibilidadPresupuestal } from '../types/cdp.types'
import { getTodayISO } from '@/utils/dateUtils'
import { EstadoCDP, ESTADO_CDP_LABELS } from '../types/cdp.types'
import { CDPTableHeader } from './CDPTableHeader'
import { CDPTableBody } from './CDPTableBody'
import { CDPTablePagination } from './CDPTablePagination'
import { logger } from '@/utils/logger'

/** Formatea fecha a DD-MM-YYYY para exportación Excel */
const formatearFechaExcel = (fecha: string): string => {
  if (!fecha) return ''
  const fechaObj = new Date(fecha)
  const dia = fechaObj.getDate().toString().padStart(2, '0')
  const mes = (fechaObj.getMonth() + 1).toString().padStart(2, '0')
  const año = fechaObj.getFullYear()
  return `${dia}-${mes}-${año}`
}

interface TablaCDPsProps {
  cdpsFiltrados: DisponibilidadPresupuestal[]
  vigenciaActual: number | null
  loading: boolean
  error: string | null
  total: number
  page: number
  setPage: (page: number) => void
  pageSize: number
  onVerCDP: (cdp: DisponibilidadPresupuestal) => void
  onEditarCDP: (id: number) => void
  onEliminarCDP: (id: number) => void
  onVerDetalleCDP?: (id: number) => void
  onDescargarPDF?: (cdp: DisponibilidadPresupuestal) => void
  onIniciarProceso?: (cdp: DisponibilidadPresupuestal) => void // Nuevo: iniciar proceso contratación
  setPageSize: (size: number) => void
}

const TablaCDPs: React.FC<TablaCDPsProps> = ({
  cdpsFiltrados,
  vigenciaActual,
  loading,
  error,
  total,
  page,
  setPage,
  pageSize,
  onVerCDP,
  onEditarCDP,
  onEliminarCDP,
  onVerDetalleCDP,
  onDescargarPDF,
  onIniciarProceso,
  setPageSize
}) => {

  const handleExportarDisponibilidades = () => {
    // Usar los datos que ya están cargados en la tabla
    if (!vigenciaActual || cdpsFiltrados.length === 0) {
      return
    }

    try {
      // Filtrar solo CDPs disponibles (ELABORADO y CERTIFICADO)
      const cdpsDisponibles = cdpsFiltrados.filter(cdp =>
        cdp.estado === EstadoCDP.ELABORADO || cdp.estado === EstadoCDP.CERTIFICADO
      )

      if (cdpsDisponibles.length === 0) {
        return
      }

      // Preparar datos para Excel con encabezado completo
      const headers = [
        'REPORTE DE DISPONIBILIDADES PRESUPUESTALES',
        `VIGENCIA FISCAL: ${vigenciaActual}`,
        `FECHA GENERACIÓN: ${formatearFechaExcel(new Date().toISOString())}`,
        `TOTAL DISPONIBILIDADES: ${cdpsDisponibles.length}`,
        '', // Fila en blanco
        // Encabezados de columnas
        'NÚMERO CDP',
        'FECHA EXPEDICIÓN',
        'CÓDIGO RUBRO',
        'NOMBRE RUBRO',
        'VALOR SOLICITADO',
        'ESTADO',
        'ELABORADO POR',
        'TIPO DE OPERACIÓN',
        'OBJETO DEL GASTO',
        'JUSTIFICACIÓN',
        'OBSERVACIONES'
      ]

      // Crear filas de datos
      const filasExcel: (string | number)[][] = []

      // Agregar encabezados informativos
      filasExcel.push([headers[0]], [headers[1]], [headers[2]], [headers[3]], [''])

      // Agregar encabezados de columnas
      filasExcel.push([
        headers[5], headers[6], headers[7], headers[8], headers[9],
        headers[10], headers[11], headers[12], headers[13], headers[14], headers[15]
      ])

      // Agregar datos de CDPs
      cdpsDisponibles.forEach(cdp => {
        // Si es multirrubro, crear una fila por cada rubro
        if (cdp.detalles && cdp.detalles.length > 1) {
          cdp.detalles.forEach((detalle, index) => {
            const codigoRubro = detalle.rubro_info?.codigo_completo ||
              `${detalle.rubro_presupuestal || index + 1}`

            const nombreRubro = detalle.rubro_info?.nombre_cuenta ||
              'Rubro sin nombre'

            // Como el backend no está enviando tipo_operacion, usar un valor por defecto más útil
            const tipoOperacion = 'Ver CDP individual para tipo específico'

            filasExcel.push([
              cdp.numero_cdp || '',
              formatearFechaExcel(cdp.fecha_expedicion || ''),
              codigoRubro,
              nombreRubro,
              Number(detalle.valor) || 0,
              ESTADO_CDP_LABELS[cdp.estado as EstadoCDP] || cdp.estado || '',
              cdp.elaborado_por_nombre || cdp.elaborado_por || '',
              tipoOperacion,
              cdp.objeto_gasto || '',
              '',
              cdp.observaciones || ''
            ])
          })
        } else {
          // CDP simple (un solo rubro)
          const codigoRubro = cdp.rubro_presupuestal_codigo ||
            `${cdp.rubro_presupuestal || 'N/A'}`

          const nombreRubro = cdp.rubro_presupuestal_nombre || 'Sin nombre'

          // Como el backend no está enviando tipo_operacion, usar un valor por defecto más útil
          const tipoOperacion = 'Ver CDP individual para tipo específico'

          filasExcel.push([
            cdp.numero_cdp || '',
            formatearFechaExcel(cdp.fecha_expedicion || ''),
            codigoRubro,
            nombreRubro,
            Number(cdp.valor_solicitado) || 0,
            ESTADO_CDP_LABELS[cdp.estado as EstadoCDP] || cdp.estado || '',
            cdp.elaborado_por_nombre || cdp.elaborado_por || '',
            tipoOperacion,
            cdp.objeto_gasto || '',
            '',
            cdp.observaciones || ''
          ])
        }
      })

      // Calcular totales sumando todos los valores mostrados en las filas
      let valorTotal = 0
      cdpsDisponibles.forEach(cdp => {
        if (cdp.detalles && cdp.detalles.length > 1) {
          cdp.detalles.forEach(detalle => {
            valorTotal += Number(detalle.valor) || 0
          })
        } else {
          valorTotal += Number(cdp.valor_solicitado) || 0
        }
      })

      filasExcel.push([
        '', '', '', 'TOTAL GENERAL:',
        valorTotal, '', '', '', '', '', ''
      ])

      // Crear workbook y worksheet
      const wb = XLSX.utils.book_new()
      const ws = XLSX.utils.aoa_to_sheet(filasExcel)

      // Aplicar formato básico
      ws['!cols'] = [
        { width: 15 }, // Número CDP
        { width: 15 }, // Fecha
        { width: 20 }, // Código Rubro
        { width: 40 }, // Nombre Rubro
        { width: 15 }, // Valor
        { width: 12 }, // Estado
        { width: 25 }, // Elaborado por
        { width: 30 }, // Dependencia
        { width: 50 }, // Objeto del gasto
        { width: 50 }, // Justificación
        { width: 30 }  // Observaciones
      ]

      XLSX.utils.book_append_sheet(wb, ws, `CDPs_${vigenciaActual}`)

      // Generar archivo y descargar
      const wbout = XLSX.write(wb, { bookType: 'xlsx', type: 'binary' })

      // Convertir a blob
      const buf = new ArrayBuffer(wbout.length)
      const view = new Uint8Array(buf)
      for (let i = 0; i < wbout.length; i++) {
        view[i] = wbout.charCodeAt(i) & 0xFF
      }

      const blob = new Blob([buf], { type: 'application/octet-stream' })
      const nombreArchivo = `Disponibilidades_Presupuestales_${vigenciaActual}_${getTodayISO()}.xlsx`

      saveAs(blob, nombreArchivo)

    } catch (error) {
      logger.error('Error generando Excel:', error)
    }
  }

  return (
    <Card className="bg-pres-bg-card border-pres-border transition-colors">
      <CDPTableHeader
        vigenciaActual={vigenciaActual}
        loading={loading}
        cdpsFiltrados={cdpsFiltrados}
        total={total}
        onExportar={handleExportarDisponibilidades}
      />

      <CardContent className="pt-0 pb-3">
        <CDPTableBody
          cdpsFiltrados={cdpsFiltrados}
          vigenciaActual={vigenciaActual}
          loading={loading}
          error={error}
          onVerCDP={onVerCDP}
          onEditarCDP={onEditarCDP}
          onEliminarCDP={onEliminarCDP}
          onVerDetalleCDP={onVerDetalleCDP}
          onDescargarPDF={onDescargarPDF}
          onIniciarProceso={onIniciarProceso}
        />

        <CDPTablePagination
          page={page}
          pageSize={pageSize}
          setPageSize={setPageSize}
          total={total}
          cdpsFiltrados={cdpsFiltrados}
          loading={loading}
          onPageChange={setPage}
          pageSizeOptions={[10, 20, 50, 100]}
        />
      </CardContent>
    </Card>
  )
}

export default memo(TablaCDPs)