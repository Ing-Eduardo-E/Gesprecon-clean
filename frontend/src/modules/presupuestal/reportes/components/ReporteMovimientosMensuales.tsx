/**
 * Componente: Reporte de Movimientos y Saldos Mensuales
 * 
 * Muestra una tabla dinámica con:
 * - Rubro
 * - Saldo Inicial
 * - Para cada mes del rango: Movimientos del Mes y Saldo Final del Mes
 * - Totales al pie de cada columna numérica
 * - Ordenamiento por columna
 * - Exportación a CSV y PDF
 * 
 * Filtros:
 * - Rango de fechas (inicio y fin obligatorios)
 * - Selección de rubros (múltiple con opción "todos")
 */
import { useState, useEffect, useMemo, Fragment } from 'react'
import { Card, CardContent, CardHeader, CardTitle, CardDescription } from '@/components/ui/card'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Checkbox } from '@/components/ui/checkbox'
import {
  Printer,
  Download,
  RefreshCw,
  Calendar,
  Filter,
  FileText,
  FileSpreadsheet,
  ChevronUp,
  ChevronDown,
  AlertCircle
} from 'lucide-react'
import { cn } from '@/lib/utils'
import { useVigenciaContext } from '@/contexts/VigenciaContextDefinition'
import { toast } from 'sonner'
import reportesService from '../services/reportesService'
import { rubrosService } from '../../presupuesto/services/rubrosService'
import type { ReporteMovimientosMensuales, RubroMovimientosMensuales } from '../types/reportes.types'
import type { RubroPresupuestal } from '../../shared/types/presupuestal.types'
import { TipoPresupuesto } from '../../shared/types/presupuestal.types'
import { logger } from '@/utils/logger'

// Formato de moneda colombiana
const formatCurrency = (value: number): string => {
  return new Intl.NumberFormat('es-CO', {
    style: 'currency',
    currency: 'COP',
    minimumFractionDigits: 2,
    maximumFractionDigits: 2
  }).format(value).replace('COP', '$')
}

// Formato compacto para moneda
const formatCurrencyCompact = (value: number): string => {
  if (value === 0) return '0.00'
  return new Intl.NumberFormat('es-CO', {
    minimumFractionDigits: 2,
    maximumFractionDigits: 2
  }).format(value)
}

// Tipo para ordenamiento
type OrdenColumna = 'codigo' | 'nombre' | 'saldo_inicial' | `mes_${number}_mov` | `mes_${number}_saldo` | 'saldo_final'
type DireccionOrden = 'asc' | 'desc'

// Icono de ordenamiento - definido fuera del componente para evitar re-creación
interface IconoOrdenProps {
  columna: OrdenColumna
  columnaOrden: OrdenColumna
  direccionOrden: DireccionOrden
}

const IconoOrden = ({ columna, columnaOrden, direccionOrden }: IconoOrdenProps) => {
  if (columnaOrden !== columna) return null
  return direccionOrden === 'asc'
    ? <ChevronUp className="h-3 w-3 inline ml-1" />
    : <ChevronDown className="h-3 w-3 inline ml-1" />
}

export default function ReporteMovimientosMensuales() {
  const { vigenciaActual } = useVigenciaContext()
  const vigenciaAnio: number = vigenciaActual && typeof vigenciaActual === 'object'
    ? vigenciaActual.anio
    : (typeof vigenciaActual === 'number' ? vigenciaActual : 0) // Sin fallback a fecha del sistema

  const [reporte, setReporte] = useState<ReporteMovimientosMensuales | null>(null)
  const [rubrosDisponibles, setRubrosDisponibles] = useState<RubroPresupuestal[]>([])
  const [cargando, setCargando] = useState(false)
  const [cargandoRubros, setCargandoRubros] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const [exportando, setExportando] = useState<'csv' | 'pdf' | null>(null)

  // Filtros
  const [fechaInicio, setFechaInicio] = useState('')
  const [fechaFin, setFechaFin] = useState('')
  const [rubrosSeleccionados, setRubrosSeleccionados] = useState<(string | number)[]>([])
  const [todosMarcados, setTodosMarcados] = useState(false)

  // Ordenamiento
  const [columnaOrden, setColumnaOrden] = useState<OrdenColumna>('codigo')
  const [direccionOrden, setDireccionOrden] = useState<DireccionOrden>('asc')

  // Cargar rubros disponibles al montar
  useEffect(() => {
    cargarRubrosDisponibles()
  }, [vigenciaAnio])

  // Cargar rubros disponibles
  const cargarRubrosDisponibles = async () => {
    if (!vigenciaAnio) return // No cargar si no hay vigencia
    setCargandoRubros(true)
    try {
      const rubros = await rubrosService.obtenerRubros(TipoPresupuesto.GASTO, vigenciaAnio)
      setRubrosDisponibles(rubros.filter(r => r.tipo === 'C')) // Solo cuentas finales
    } catch (err) {
      logger.error('Error al cargar rubros:', err)
      toast.error('Error al cargar rubros disponibles')
    } finally {
      setCargandoRubros(false)
    }
  }

  // Toggle selección de todos los rubros
  const toggleTodosRubros = () => {
    if (todosMarcados) {
      setRubrosSeleccionados([])
      setTodosMarcados(false)
    } else {
      setRubrosSeleccionados(rubrosDisponibles.map(r => r.id))
      setTodosMarcados(true)
    }
  }

  // Toggle selección individual de rubro
  const toggleRubro = (rubroId: string | number) => {
    setRubrosSeleccionados(prev => {
      const nuevos = prev.includes(rubroId)
        ? prev.filter(id => id !== rubroId)
        : [...prev, rubroId]

      // Actualizar estado de "todos marcados"
      setTodosMarcados(nuevos.length === rubrosDisponibles.length)
      return nuevos
    })
  }

  // Validar filtros
  const filtrosValidos = useMemo(() => {
    if (!fechaInicio || !fechaFin) return false
    if (new Date(fechaInicio) > new Date(fechaFin)) return false
    return true
  }, [fechaInicio, fechaFin])

  // Cargar reporte
  const cargarReporte = async () => {
    if (!filtrosValidos) {
      toast.error('Por favor complete los filtros correctamente')
      return
    }

    setCargando(true)
    setError(null)

    try {
      const rubrosAConsultar = rubrosSeleccionados.length > 0
        ? rubrosSeleccionados.map(id => Number(id))
        : undefined
      const data = await reportesService.obtenerReporteMovimientosMensuales(
        vigenciaAnio,
        fechaInicio,
        fechaFin,
        rubrosAConsultar
      )
      setReporte(data)
      toast.success('Reporte generado exitosamente')
    } catch (err: unknown) {
      const errorMsg = err instanceof Error ? err.message : 'Error al cargar el reporte'
      setError(errorMsg)
      toast.error(errorMsg)
    } finally {
      setCargando(false)
    }
  }

  // Ordenar datos
  const rubrosOrdenados = useMemo(() => {
    if (!reporte) return []

    const rubros = [...reporte.rubros]

    rubros.sort((a, b) => {
      let valorA: string | number
      let valorB: string | number

      if (columnaOrden === 'codigo') {
        valorA = a.codigo
        valorB = b.codigo
      } else if (columnaOrden === 'nombre') {
        valorA = a.nombre
        valorB = b.nombre
      } else if (columnaOrden === 'saldo_inicial') {
        valorA = a.saldo_inicial
        valorB = b.saldo_inicial
      } else if (columnaOrden === 'saldo_final') {
        valorA = a.saldo_final_periodo
        valorB = b.saldo_final_periodo
      } else if (columnaOrden.startsWith('mes_')) {
        const [, mesStr, campo] = columnaOrden.split('_')
        const mes = parseInt(mesStr)
        const movA = a.movimientos_por_mes.find(m => m.mes === mes)
        const movB = b.movimientos_por_mes.find(m => m.mes === mes)
        valorA = campo === 'mov' ? (movA?.movimientos || 0) : (movA?.saldo_final || 0)
        valorB = campo === 'mov' ? (movB?.movimientos || 0) : (movB?.saldo_final || 0)
      } else {
        valorA = a.codigo
        valorB = b.codigo
      }

      if (typeof valorA === 'string' && typeof valorB === 'string') {
        return direccionOrden === 'asc'
          ? valorA.localeCompare(valorB)
          : valorB.localeCompare(valorA)
      }

      return direccionOrden === 'asc'
        ? (valorA as number) - (valorB as number)
        : (valorB as number) - (valorA as number)
    })

    return rubros
  }, [reporte, columnaOrden, direccionOrden])

  // Cambiar ordenamiento
  const cambiarOrden = (columna: OrdenColumna) => {
    if (columnaOrden === columna) {
      setDireccionOrden(prev => prev === 'asc' ? 'desc' : 'asc')
    } else {
      setColumnaOrden(columna)
      setDireccionOrden('asc')
    }
  }

  // Exportar a Excel
  const exportarExcel = async () => {
    if (!reporte) return

    setExportando('csv')
    try {
      const rubrosAConsultar = rubrosSeleccionados.length > 0
        ? rubrosSeleccionados.map(id => Number(id))
        : undefined
      await reportesService.exportarExcelMovimientosMensuales(
        vigenciaAnio,
        fechaInicio,
        fechaFin,
        rubrosAConsultar
      )
      toast.success('Archivo Excel descargado exitosamente')
    } catch (err) {
      logger.error('Error:', err)
      toast.error('Error al exportar a Excel')
    } finally {
      setExportando(null)
    }
  }

  // Exportar a PDF
  const exportarPDF = async () => {
    if (!reporte) return

    setExportando('pdf')
    try {
      const rubrosAConsultar = rubrosSeleccionados.length > 0
        ? rubrosSeleccionados.map(id => Number(id))
        : undefined
      await reportesService.exportarPDFMovimientosMensuales(
        vigenciaAnio,
        fechaInicio,
        fechaFin,
        rubrosAConsultar
      )
      toast.success('Archivo PDF descargado exitosamente')
    } catch (err) {
      logger.error('Error:', err)
      toast.error('Error al exportar a PDF')
    } finally {
      setExportando(null)
    }
  }

  return (
    <Card className="border-pres-border shadow-sm bg-pres-bg-card transition-colors print:shadow-none print:border-none">
      <CardHeader className="pb-4 print:pb-2">
        <div className="flex items-start justify-between">
          <div>
            <CardTitle className="text-xl font-bold text-pres-text">
              Reporte de Movimientos y Saldos Mensuales
            </CardTitle>
            <CardDescription className="text-pres-text-secondary">
              Desglose mes a mes de movimientos y saldos por rubro presupuestal.
            </CardDescription>
          </div>
          {reporte && (
            <div className="flex gap-2 print:hidden">
              <Button variant="outline" onClick={() => window.print()}>
                <Printer className="h-4 w-4 mr-2" />
                Imprimir
              </Button>
              <Button
                onClick={exportarExcel}
                disabled={exportando === 'csv'}
                className="bg-green-600 hover:bg-green-700"
              >
                <FileSpreadsheet className={cn("h-4 w-4 mr-2", exportando === 'csv' && "animate-pulse")} />
                {exportando === 'csv' ? 'Exportando...' : 'Excel'}
              </Button>
              <Button
                onClick={exportarPDF}
                disabled={exportando === 'pdf'}
                className="bg-red-600 hover:bg-red-700"
              >
                <FileText className={cn("h-4 w-4 mr-2", exportando === 'pdf' && "animate-pulse")} />
                {exportando === 'pdf' ? 'Exportando...' : 'PDF'}
              </Button>
            </div>
          )}
        </div>
      </CardHeader>

      <CardContent className="space-y-6">
        {/* Filtros */}
        <div className="space-y-4 p-4 bg-pres-bg-inset rounded-lg border border-pres-border">
          <div className="flex items-center gap-2 text-sm font-semibold text-pres-text-secondary">
            <Filter className="h-4 w-4" />
            Filtros de Consulta
          </div>

          {/* Rango de Fechas */}
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            <div>
              <label className="text-sm font-medium text-pres-text-secondary mb-1 block">
                <Calendar className="h-4 w-4 inline mr-1" />
                Fecha Inicio <span className="text-red-500">*</span>
              </label>
              <Input
                type="date"
                value={fechaInicio}
                onChange={(e) => setFechaInicio(e.target.value)}
                max={fechaFin || undefined}
                className="h-10"
              />
            </div>

            <div>
              <label className="text-sm font-medium text-pres-text-secondary mb-1 block">
                <Calendar className="h-4 w-4 inline mr-1" />
                Fecha Fin <span className="text-red-500">*</span>
              </label>
              <Input
                type="date"
                value={fechaFin}
                onChange={(e) => setFechaFin(e.target.value)}
                min={fechaInicio || undefined}
                className="h-10"
              />
            </div>
          </div>

          {/* Selector de Rubros */}
          <div>
            <label className="text-sm font-medium text-pres-text-secondary mb-2 block">
              Rubros a Incluir
            </label>

            <div className="mb-3 p-2 bg-pres-bg-card rounded border border-pres-border">
              <label className="flex items-center gap-2 cursor-pointer">
                <Checkbox
                  checked={todosMarcados}
                  onCheckedChange={toggleTodosRubros}
                  disabled={cargandoRubros}
                />
                <span className="text-sm font-medium text-pres-text">
                  Seleccionar todos los rubros
                </span>
              </label>
            </div>

            <div className="max-h-48 overflow-y-auto border border-pres-border rounded bg-pres-bg-card">
              {cargandoRubros ? (
                <div className="p-4 text-center text-sm text-pres-text-muted">
                  <RefreshCw className="h-4 w-4 animate-spin inline mr-2" />
                  Cargando rubros...
                </div>
              ) : rubrosDisponibles.length === 0 ? (
                <div className="p-4 text-center text-sm text-pres-text-muted">
                  <AlertCircle className="h-4 w-4 inline mr-2" />
                  No hay rubros disponibles
                </div>
              ) : (
                <div className="divide-y divide-pres-border">
                  {rubrosDisponibles.map(rubro => (
                    <label
                      key={rubro.id}
                      className="flex items-center gap-2 p-2 hover:bg-pres-bg-inset cursor-pointer"
                    >
                      <Checkbox
                        checked={rubrosSeleccionados.includes(rubro.id)}
                        onCheckedChange={() => toggleRubro(rubro.id)}
                      />
                      <span className="text-xs font-mono text-pres-text-secondary">{rubro.codigo_completo}</span>
                      <span className="text-xs text-pres-text-secondary flex-1">{rubro.nombre_cuenta}</span>
                    </label>
                  ))}
                </div>
              )}
            </div>

            {rubrosSeleccionados.length > 0 && !todosMarcados && (
              <p className="mt-2 text-xs text-blue-600">
                {rubrosSeleccionados.length} rubro(s) seleccionado(s)
              </p>
            )}
          </div>

          {/* Botón Generar */}
          <div className="flex justify-end">
            <Button
              onClick={cargarReporte}
              disabled={!filtrosValidos || cargando}
              className="h-10 bg-blue-600 hover:bg-blue-700"
            >
              {cargando ? (
                <>
                  <RefreshCw className="h-4 w-4 mr-2 animate-spin" />
                  Generando...
                </>
              ) : (
                <>
                  <Filter className="h-4 w-4 mr-2" />
                  Generar Reporte
                </>
              )}
            </Button>
          </div>
        </div>

        {/* Estado de carga o error */}
        {cargando && !reporte && (
          <div className="text-center py-12">
            <RefreshCw className="h-8 w-8 animate-spin mx-auto text-blue-600 opacity-50" />
                        <p className="mt-4 text-sm font-medium text-pres-text-muted">Generando reporte...</p>
          </div>
        )}

        {error && !reporte && (
          <div className="text-center py-12 text-red-600">
            <AlertCircle className="h-8 w-8 mx-auto mb-2" />
            <p>{error}</p>
            <Button onClick={cargarReporte} className="mt-4" variant="outline">
              Reintentar
            </Button>
          </div>
        )}

        {/* Tabla del Reporte */}
        {reporte && (
          <>
            <div className="flex items-center gap-2 text-sm text-pres-rpt-info-text bg-pres-rpt-info-bg p-3 rounded-lg border border-pres-rpt-info-border transition-colors">
              <Calendar className="h-4 w-4 text-pres-rpt-info-accent" />
              <span>
                <strong>Período:</strong> {reporte.fecha_inicio} a {reporte.fecha_fin} |
                <strong className="ml-2">Total rubros:</strong> {reporte.rubros.length}
              </span>
            </div>

            <div className="overflow-x-auto">
              <table className="w-full border-collapse text-[11px] print:text-[9px]">
                <thead>
                  <tr className="bg-pres-rpt-thead-bg text-pres-rpt-thead-text transition-colors">
                    <th
                      className="p-2 border border-pres-rpt-thead-border text-center font-semibold w-24 cursor-pointer hover:bg-pres-rpt-thead-hover"
                      onClick={() => cambiarOrden('codigo')}
                    >
                      Código <IconoOrden columna="codigo" columnaOrden={columnaOrden} direccionOrden={direccionOrden} />
                    </th>
                    <th
                      className="p-2 border border-pres-rpt-thead-border text-left font-semibold cursor-pointer hover:bg-pres-rpt-thead-hover"
                      onClick={() => cambiarOrden('nombre')}
                    >
                      Rubro <IconoOrden columna="nombre" columnaOrden={columnaOrden} direccionOrden={direccionOrden} />
                    </th>
                    <th
                      className="p-2 border border-pres-rpt-thead-border text-center font-semibold w-28 cursor-pointer hover:bg-pres-rpt-thead-hover"
                      onClick={() => cambiarOrden('saldo_inicial')}
                    >
                      Saldo Inicial <IconoOrden columna="saldo_inicial" columnaOrden={columnaOrden} direccionOrden={direccionOrden} />
                    </th>

                    {/* Columnas de meses */}
                    {reporte.rubros[0]?.movimientos_por_mes.map(mes => (
                      <th key={mes.mes} colSpan={2} className="p-2 border border-pres-rpt-thead-border text-center font-semibold bg-pres-rpt-thead-month-bg">
                        {mes.nombre_mes}
                      </th>
                    ))}

                    <th
                      className="p-2 border border-pres-rpt-thead-border text-center font-semibold w-28 bg-pres-rpt-final-header-bg cursor-pointer hover:bg-pres-rpt-final-header-hover"
                      onClick={() => cambiarOrden('saldo_final')}
                    >
                      Saldo Final <IconoOrden columna="saldo_final" columnaOrden={columnaOrden} direccionOrden={direccionOrden} />
                    </th>
                  </tr>

                  {/* Sub-encabezados */}
                  <tr className="bg-pres-bg-inset text-[9px] transition-colors">
                    <th colSpan={3} className="border border-pres-border"></th>
                    {reporte.rubros[0]?.movimientos_por_mes.map(mes => (
                      <Fragment key={`sub-${mes.mes}`}>
                        <th
                          className="p-1 border border-pres-border text-center text-pres-rpt-sub-mov-text bg-pres-rpt-sub-mov-bg w-24 cursor-pointer hover:bg-pres-rpt-sub-mov-hover"
                          onClick={() => cambiarOrden(`mes_${mes.mes}_mov` as OrdenColumna)}
                        >
                          Movimientos <IconoOrden columna={`mes_${mes.mes}_mov` as OrdenColumna} columnaOrden={columnaOrden} direccionOrden={direccionOrden} />
                        </th>
                        <th
                          className="p-1 border border-pres-border text-center text-pres-rpt-sub-saldo-text bg-pres-rpt-sub-saldo-bg w-24 cursor-pointer hover:bg-pres-rpt-sub-saldo-hover"
                          onClick={() => cambiarOrden(`mes_${mes.mes}_saldo` as OrdenColumna)}
                        >
                          Saldo Final <IconoOrden columna={`mes_${mes.mes}_saldo` as OrdenColumna} columnaOrden={columnaOrden} direccionOrden={direccionOrden} />
                        </th>
                      </Fragment>
                    ))}
                    <th className="border border-pres-border bg-pres-rpt-sub-final-bg"></th>
                  </tr>
                </thead>

                <tbody>
                  {rubrosOrdenados.map((rubro) => (
                    <tr
                      key={rubro.id}
                      className="hover:bg-pres-bg-inset transition-colors"
                    >
                      <td className="p-2 border border-pres-border text-pres-text-secondary font-mono text-[10px]">
                        {rubro.codigo}
                      </td>
                      <td className="p-2 border border-pres-border text-pres-text text-[10px]">
                        {rubro.nombre}
                      </td>
                      <td className="p-2 border border-pres-border text-right font-mono">
                        {formatCurrencyCompact(rubro.saldo_inicial)}
                      </td>

                      {rubro.movimientos_por_mes.map(mes => (
                        <Fragment key={`${rubro.id}-${mes.mes}`}>
                          <td
                            className={cn(
                              "p-2 border border-pres-border text-right font-mono bg-pres-rpt-cell-mov-bg transition-colors",
                              mes.movimientos > 0 ? "text-pres-rpt-val-blue" : mes.movimientos < 0 ? "text-pres-rpt-val-red" : "text-pres-text-muted"
                            )}
                          >
                            {formatCurrencyCompact(mes.movimientos)}
                          </td>
                          <td
                            className={cn(
                              "p-2 border border-pres-border text-right font-mono bg-pres-rpt-cell-saldo-bg transition-colors",
                              mes.saldo_final > 0 ? "text-pres-rpt-val-green" : mes.saldo_final < 0 ? "text-pres-rpt-val-red" : "text-pres-text-muted"
                            )}
                          >
                            {formatCurrencyCompact(mes.saldo_final)}
                          </td>
                        </Fragment>
                      ))}

                      <td className={cn(
                        "p-2 border border-pres-border text-right font-mono font-bold bg-pres-rpt-cell-final-bg transition-colors",
                        rubro.saldo_final_periodo > 0 ? "text-pres-rpt-val-indigo" : "text-pres-rpt-val-red"
                      )}>
                        {formatCurrency(rubro.saldo_final_periodo)}
                      </td>
                    </tr>
                  ))}

                  {/* Fila de totales */}
                  <tr className="bg-pres-bg-inset font-bold">
                    <td colSpan={2} className="p-2 border border-pres-border text-right text-pres-text">
                      TOTALES
                    </td>
                    <td className="p-2 border border-pres-border text-right font-mono text-pres-text">
                      {formatCurrency(reporte.totales.saldo_inicial_total)}
                    </td>

                    {reporte.totales.movimientos_por_mes.map(mes => (
                      <Fragment key={`total-${mes.mes}`}>
                        <td
                          className={cn(
                            "p-2 border border-pres-border text-right font-mono bg-pres-rpt-total-mov-bg transition-colors",
                            mes.total_movimientos > 0 ? "text-pres-rpt-val-blue-strong" : mes.total_movimientos < 0 ? "text-pres-rpt-val-red-strong" : "text-pres-text-secondary"
                          )}
                        >
                          {formatCurrency(mes.total_movimientos)}
                        </td>
                        <td
                          className={cn(
                            "p-2 border border-pres-border text-right font-mono bg-pres-rpt-total-saldo-bg transition-colors",
                            mes.saldo_final > 0 ? "text-pres-rpt-val-green-strong" : "text-pres-rpt-val-red-strong"
                          )}
                        >
                          {formatCurrency(mes.saldo_final)}
                        </td>
                      </Fragment>
                    ))}

                    <td className={cn(
                      "p-2 border border-pres-border text-right font-mono font-bold bg-pres-rpt-total-final-bg transition-colors",
                      reporte.totales.saldo_final_total > 0 ? "text-pres-rpt-val-indigo-strong" : "text-pres-rpt-val-red-strong"
                    )}>
                      {formatCurrency(reporte.totales.saldo_final_total)}
                    </td>
                  </tr>
                </tbody>
              </table>
            </div>

            {/* Botón de actualizar */}
            <div className="flex justify-end gap-3 print:hidden">
              <Button
                variant="outline"
                onClick={cargarReporte}
                disabled={cargando}
              >
                <RefreshCw className={cn("h-4 w-4 mr-2", cargando && "animate-spin")} />
                Actualizar
              </Button>
            </div>
          </>
        )}
      </CardContent>

      {/* Estilos de impresión */}
      <style>{`
        @media print {
          body * {
            visibility: hidden;
          }
          .print\\:hidden {
            display: none !important;
          }
          [class*="Card"] {
            visibility: visible;
            position: absolute;
            left: 0;
            top: 0;
            width: 100%;
          }
          [class*="Card"] * {
            visibility: visible;
          }
          table {
            font-size: 7px !important;
          }
          @page {
            size: landscape;
            margin: 0.5cm;
          }
        }
      `}</style>
    </Card>
  )
}
