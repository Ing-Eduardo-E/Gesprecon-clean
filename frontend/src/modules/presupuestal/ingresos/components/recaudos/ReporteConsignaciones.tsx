/**
 * Componente: Reporte de Consignaciones / Recaudos
 * 
 * Muestra un reporte filtrable con:
 * - Fecha del recaudo
 * - Número de recibo
 * - Nombre del deudor (tercero)
 * - Tipo de transferencia (medio de pago)
 * - Valor
 * 
 * Permite exportar a Excel y filtrar por rango de fechas y medio de pago.
 */
import React, { useState, useMemo } from 'react'
import { getTodayISO } from '@/utils/dateUtils'
import {
  Dialog,
  DialogContent,
  DialogHeader,
  DialogTitle,
  DialogDescription,
} from '@/components/ui/dialog'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from '@/components/ui/select'
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
  TableFooter,
} from '@/components/ui/table'
import { Badge } from '@/components/ui/badge'
import { 
  Download, 
  Printer, 
  FileSpreadsheet,
  Filter,
  Calendar
} from 'lucide-react'
import * as XLSX from 'xlsx'
import { formatCurrency } from '@/lib/utils'
import type { IngresoRecaudadoList } from '../../types'
import { MedioPago, MedioPagoLabels, EstadoRecaudo } from '../../types/enums'

interface ReporteConsignacionesProps {
  open: boolean
  onOpenChange: (open: boolean) => void
  recaudos: IngresoRecaudadoList[]
}

export const ReporteConsignaciones: React.FC<ReporteConsignacionesProps> = ({
  open,
  onOpenChange,
  recaudos,
}) => {
  // Filtros
  const [fechaDesde, setFechaDesde] = useState<string>('')
  const [fechaHasta, setFechaHasta] = useState<string>('')
  const [medioPagoFiltro, setMedioPagoFiltro] = useState<string>('todos')
  const [estadoFiltro, setEstadoFiltro] = useState<string>('activos')

  // Formatear fecha para mostrar
  const formatDate = (dateString: string) => {
    if (!dateString) return '-'
    const [year, month, day] = dateString.split('-')
    return `${day}/${month}/${year}`
  }

  // Filtrar recaudos según criterios
  const recaudosFiltrados = useMemo(() => {
    let filtrados = [...recaudos]

    // Filtrar por estado (por defecto solo activos, no anulados)
    if (estadoFiltro === 'activos') {
      filtrados = filtrados.filter(r => r.estado !== EstadoRecaudo.ANULADO)
    } else if (estadoFiltro === 'anulados') {
      filtrados = filtrados.filter(r => r.estado === EstadoRecaudo.ANULADO)
    }
    // Si es 'todos', no filtrar por estado

    // Filtrar por fecha desde
    if (fechaDesde) {
      filtrados = filtrados.filter(r => r.fecha_recaudo >= fechaDesde)
    }

    // Filtrar por fecha hasta
    if (fechaHasta) {
      filtrados = filtrados.filter(r => r.fecha_recaudo <= fechaHasta)
    }

    // Filtrar por medio de pago
    if (medioPagoFiltro && medioPagoFiltro !== 'todos') {
      filtrados = filtrados.filter(r => r.medio_pago === medioPagoFiltro)
    }

    // Ordenar por fecha descendente
    filtrados.sort((a, b) => b.fecha_recaudo.localeCompare(a.fecha_recaudo))

    return filtrados
  }, [recaudos, fechaDesde, fechaHasta, medioPagoFiltro, estadoFiltro])

  // Calcular total
  const totalRecaudos = useMemo(() => {
    return recaudosFiltrados.reduce(
      (acc, r) => acc + parseFloat(r.valor_recaudado),
      0
    )
  }, [recaudosFiltrados])

  // Exportar a Excel
  const exportarExcel = () => {
    const datosExcel = recaudosFiltrados.map(r => ({
      'Fecha': formatDate(r.fecha_recaudo),
      'No. Recibo': r.numero_recaudo,
      'Recibo Caja': r.recibo_caja || '-',
      'Deudor': r.tercero_nombre,
      'NIT/CC': r.tercero_nit,
      'Tipo Transferencia': MedioPagoLabels[r.medio_pago] || r.medio_pago,
      'No. Transacción': r.numero_transaccion || '-',
      'Banco': r.banco || '-',
      'Valor': parseFloat(r.valor_recaudado),
      'Estado': r.estado_display,
    }))

    // Agregar fila de totales
    datosExcel.push({
      'Fecha': '',
      'No. Recibo': '',
      'Recibo Caja': '',
      'Deudor': '',
      'NIT/CC': '',
      'Tipo Transferencia': '',
      'No. Transacción': '',
      'Banco': 'TOTAL:',
      'Valor': totalRecaudos,
      'Estado': '',
    })

    const ws = XLSX.utils.json_to_sheet(datosExcel)
    
    // Ajustar anchos de columna
    ws['!cols'] = [
      { wch: 12 },  // Fecha
      { wch: 18 },  // No. Recibo
      { wch: 12 },  // Recibo Caja
      { wch: 35 },  // Deudor
      { wch: 15 },  // NIT/CC
      { wch: 20 },  // Tipo Transferencia
      { wch: 18 },  // No. Transacción
      { wch: 15 },  // Banco
      { wch: 18 },  // Valor
      { wch: 12 },  // Estado
    ]

    const wb = XLSX.utils.book_new()
    XLSX.utils.book_append_sheet(wb, ws, 'Consignaciones')

    // Generar nombre del archivo con fecha
    const fechaActual = getTodayISO()
    const nombreArchivo = `Reporte_Consignaciones_${fechaActual}.xlsx`

    XLSX.writeFile(wb, nombreArchivo)
  }

  // Imprimir reporte
  const imprimirReporte = () => {
    const contenido = `
      <!DOCTYPE html>
      <html>
      <head>
        <title>Reporte de Consignaciones</title>
        <style>
          body { font-family: Arial, sans-serif; margin: 20px; }
          h1 { text-align: center; color: #333; font-size: 18px; }
          .filtros { margin-bottom: 15px; font-size: 12px; color: #666; }
          table { width: 100%; border-collapse: collapse; margin-top: 10px; font-size: 11px; }
          th, td { border: 1px solid #ddd; padding: 6px; text-align: left; }
          th { background-color: #f4f4f4; font-weight: bold; }
          .valor { text-align: right; }
          .total-row { font-weight: bold; background-color: #f9f9f9; }
          .fecha { white-space: nowrap; }
          @media print {
            body { margin: 10mm; }
            .no-print { display: none; }
          }
        </style>
      </head>
      <body>
        <h1>REPORTE DE CONSIGNACIONES</h1>
        <div class="filtros">
          ${fechaDesde || fechaHasta ? `Período: ${fechaDesde ? formatDate(fechaDesde) : 'Inicio'} - ${fechaHasta ? formatDate(fechaHasta) : 'Actual'}` : 'Todos los períodos'}
          ${medioPagoFiltro !== 'todos' ? ` | Medio de pago: ${MedioPagoLabels[medioPagoFiltro as MedioPago] || medioPagoFiltro}` : ''}
        </div>
        <table>
          <thead>
            <tr>
              <th>Fecha</th>
              <th>No. Recibo</th>
              <th>Deudor</th>
              <th>NIT/CC</th>
              <th>Tipo Transferencia</th>
              <th>Valor</th>
            </tr>
          </thead>
          <tbody>
            ${recaudosFiltrados.map(r => `
              <tr>
                <td class="fecha">${formatDate(r.fecha_recaudo)}</td>
                <td>${r.numero_recaudo}</td>
                <td>${r.tercero_nombre}</td>
                <td>${r.tercero_nit}</td>
                <td>${MedioPagoLabels[r.medio_pago] || r.medio_pago}</td>
                <td class="valor">${formatCurrency(parseFloat(r.valor_recaudado))}</td>
              </tr>
            `).join('')}
          </tbody>
          <tfoot>
            <tr class="total-row">
              <td colspan="5" style="text-align: right;">TOTAL:</td>
              <td class="valor">${formatCurrency(totalRecaudos)}</td>
            </tr>
          </tfoot>
        </table>
        <div style="margin-top: 20px; font-size: 10px; color: #999;">
          Generado el: ${new Date().toLocaleString('es-CO')} | Total registros: ${recaudosFiltrados.length}
        </div>
      </body>
      </html>
    `

    const ventana = window.open('', '_blank')
    if (ventana) {
      ventana.document.write(contenido)
      ventana.document.close()
      ventana.print()
    }
  }

  // Limpiar filtros
  const limpiarFiltros = () => {
    setFechaDesde('')
    setFechaHasta('')
    setMedioPagoFiltro('todos')
    setEstadoFiltro('activos')
  }

  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <DialogContent className="max-w-6xl max-h-[90vh] overflow-hidden flex flex-col">
        <DialogHeader>
          <DialogTitle className="flex items-center gap-2">
            <FileSpreadsheet className="h-5 w-5" />
            Reporte de Consignaciones
          </DialogTitle>
          <DialogDescription>
            Listado de recaudos con filtros por fecha y medio de pago
          </DialogDescription>
        </DialogHeader>

        {/* Filtros */}
        <div className="grid grid-cols-1 md:grid-cols-5 gap-4 py-4 border-b">
          <div className="space-y-2">
            <Label htmlFor="fechaDesde" className="flex items-center gap-1">
              <Calendar className="h-3 w-3" />
              Desde
            </Label>
            <Input
              id="fechaDesde"
              type="date"
              value={fechaDesde}
              onChange={(e) => setFechaDesde(e.target.value)}
            />
          </div>

          <div className="space-y-2">
            <Label htmlFor="fechaHasta" className="flex items-center gap-1">
              <Calendar className="h-3 w-3" />
              Hasta
            </Label>
            <Input
              id="fechaHasta"
              type="date"
              value={fechaHasta}
              onChange={(e) => setFechaHasta(e.target.value)}
            />
          </div>

          <div className="space-y-2">
            <Label>Medio de Pago</Label>
            <Select value={medioPagoFiltro} onValueChange={setMedioPagoFiltro}>
              <SelectTrigger>
                <SelectValue placeholder="Todos" />
              </SelectTrigger>
              <SelectContent>
                <SelectItem value="todos">Todos los medios</SelectItem>
                {Object.entries(MedioPagoLabels).map(([key, label]) => (
                  <SelectItem key={key} value={key}>{label}</SelectItem>
                ))}
              </SelectContent>
            </Select>
          </div>

          <div className="space-y-2">
            <Label>Estado</Label>
            <Select value={estadoFiltro} onValueChange={setEstadoFiltro}>
              <SelectTrigger>
                <SelectValue placeholder="Activos" />
              </SelectTrigger>
              <SelectContent>
                <SelectItem value="activos">Solo activos</SelectItem>
                <SelectItem value="todos">Todos</SelectItem>
                <SelectItem value="anulados">Solo anulados</SelectItem>
              </SelectContent>
            </Select>
          </div>

          <div className="flex items-end">
            <Button variant="outline" onClick={limpiarFiltros} className="w-full">
              <Filter className="h-4 w-4 mr-2" />
              Limpiar
            </Button>
          </div>
        </div>

        {/* Tabla de resultados */}
        <div className="flex-1 overflow-auto">
          <Table>
            <TableHeader className="sticky top-0 bg-pres-bg-card">
              <TableRow>
                <TableHead className="w-24">Fecha</TableHead>
                <TableHead className="w-36">No. Recibo</TableHead>
                <TableHead>Deudor</TableHead>
                <TableHead className="w-28">NIT/CC</TableHead>
                <TableHead className="w-40">Tipo Transferencia</TableHead>
                <TableHead className="w-36 text-right">Valor</TableHead>
              </TableRow>
            </TableHeader>
            <TableBody>
              {recaudosFiltrados.length === 0 ? (
                <TableRow>
                  <TableCell colSpan={6} className="text-center py-8 text-muted-foreground">
                    No se encontraron registros con los filtros aplicados
                  </TableCell>
                </TableRow>
              ) : (
                recaudosFiltrados.map((recaudo) => (
                  <TableRow key={recaudo.id}>
                    <TableCell className="font-mono text-sm">
                      {formatDate(recaudo.fecha_recaudo)}
                    </TableCell>
                    <TableCell className="font-mono text-sm">
                      {recaudo.numero_recaudo}
                      {recaudo.recibo_caja && (
                        <span className="block text-xs text-muted-foreground">
                          RC: {recaudo.recibo_caja}
                        </span>
                      )}
                    </TableCell>
                    <TableCell>
                      <div className="font-medium">{recaudo.tercero_nombre}</div>
                    </TableCell>
                    <TableCell className="font-mono text-sm">
                      {recaudo.tercero_nit}
                    </TableCell>
                    <TableCell>
                      <Badge variant="outline" className="font-normal">
                        {MedioPagoLabels[recaudo.medio_pago] || recaudo.medio_pago}
                      </Badge>
                      {recaudo.banco && (
                        <span className="block text-xs text-muted-foreground mt-1">
                          {recaudo.banco}
                        </span>
                      )}
                    </TableCell>
                    <TableCell className="text-right font-mono font-semibold">
                      {formatCurrency(parseFloat(recaudo.valor_recaudado))}
                    </TableCell>
                  </TableRow>
                ))
              )}
            </TableBody>
            {recaudosFiltrados.length > 0 && (
              <TableFooter>
                <TableRow>
                  <TableCell colSpan={5} className="text-right font-semibold">
                    TOTAL ({recaudosFiltrados.length} registros):
                  </TableCell>
                  <TableCell className="text-right font-mono font-bold text-lg">
                    {formatCurrency(totalRecaudos)}
                  </TableCell>
                </TableRow>
              </TableFooter>
            )}
          </Table>
        </div>

        {/* Botones de acción */}
        <div className="flex justify-between items-center pt-4 border-t">
          <div className="text-sm text-muted-foreground">
            Mostrando {recaudosFiltrados.length} de {recaudos.length} registros
          </div>
          <div className="flex gap-2">
            <Button variant="outline" onClick={imprimirReporte}>
              <Printer className="h-4 w-4 mr-2" />
              Imprimir
            </Button>
            <Button onClick={exportarExcel}>
              <Download className="h-4 w-4 mr-2" />
              Exportar Excel
            </Button>
          </div>
        </div>
      </DialogContent>
    </Dialog>
  )
}

export default ReporteConsignaciones
