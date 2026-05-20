/**
 * Componente: Reporte de Modificaciones Presupuestales
 * 
 * Muestra una tabla jerárquica con:
 * - Presupuesto Inicial
 * - Adiciones (M.A. = Meses Anteriores, E.M. = Este Mes/Período, Total)
 * - Reducciones (M.A., E.M., Total)
 * - Presupuesto Modificado
 * 
 * Lógica de períodos:
 * - M.A.: Acumulado desde inicio del año hasta el período anterior
 * - E.M.: Modificaciones del período seleccionado
 * - Total: M.A. + E.M.
 */
import { useState, useEffect, useMemo } from 'react'
import { Card, CardContent, CardHeader, CardTitle, CardDescription } from '@/components/ui/card'
import { Button } from '@/components/ui/button'
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select'
import { Printer, Download, RefreshCw, ChevronRight, ChevronDown, Calendar, Filter, Maximize2, Minimize2 } from 'lucide-react'
import { cn } from '@/lib/utils'
import { useVigenciaContext } from '@/contexts/VigenciaContextDefinition'
import { toast } from 'sonner'
import reportesService from '../services/reportesService'
import type { ReporteModificaciones, RubroModificacion, TipoReporte } from '../types/reportes.types'
import { logger } from '@/utils/logger'

interface ReporteModificacionesPresupuestoProps {
  tipo: TipoReporte
}

// Tipos de período
type TipoPeriodo = 'mensual' | 'trimestral' | 'semestral' | 'anual'

// Meses del año
const MESES = [
  { value: 1, label: 'Enero' },
  { value: 2, label: 'Febrero' },
  { value: 3, label: 'Marzo' },
  { value: 4, label: 'Abril' },
  { value: 5, label: 'Mayo' },
  { value: 6, label: 'Junio' },
  { value: 7, label: 'Julio' },
  { value: 8, label: 'Agosto' },
  { value: 9, label: 'Septiembre' },
  { value: 10, label: 'Octubre' },
  { value: 11, label: 'Noviembre' },
  { value: 12, label: 'Diciembre' }
]

// Trimestres
const TRIMESTRES = [
  { value: 1, label: 'Primer Trimestre (Ene-Mar)', meses: [1, 2, 3] },
  { value: 2, label: 'Segundo Trimestre (Abr-Jun)', meses: [4, 5, 6] },
  { value: 3, label: 'Tercer Trimestre (Jul-Sep)', meses: [7, 8, 9] },
  { value: 4, label: 'Cuarto Trimestre (Oct-Dic)', meses: [10, 11, 12] }
]

// Semestres
const SEMESTRES = [
  { value: 1, label: 'Primer Semestre (Ene-Jun)', meses: [1, 2, 3, 4, 5, 6] },
  { value: 2, label: 'Segundo Semestre (Jul-Dic)', meses: [7, 8, 9, 10, 11, 12] }
]

// Función para obtener fechas del período
const obtenerFechasPeriodo = (
  tipoPeriodo: TipoPeriodo,
  valorPeriodo: number,
  vigencia: number
): { fechaInicioMA: string; fechaFinMA: string; fechaInicioEM: string; fechaFinEM: string } => {
  let mesInicioEM: number
  let mesFinEM: number

  switch (tipoPeriodo) {
    case 'mensual':
      mesInicioEM = valorPeriodo
      mesFinEM = valorPeriodo
      break
    case 'trimestral':
      const trimestre = TRIMESTRES.find(t => t.value === valorPeriodo)
      if (!trimestre) {
        // Si no se encuentra el trimestre, usar el primero por defecto
        mesInicioEM = TRIMESTRES[0].meses[0]
        mesFinEM = TRIMESTRES[0].meses[TRIMESTRES[0].meses.length - 1]
      } else {
        mesInicioEM = trimestre.meses[0]
        mesFinEM = trimestre.meses[trimestre.meses.length - 1]
      }
      break
    case 'semestral':
      const semestre = SEMESTRES.find(s => s.value === valorPeriodo)
      if (!semestre) {
        // Si no se encuentra el semestre, usar el primero por defecto
        mesInicioEM = SEMESTRES[0].meses[0]
        mesFinEM = SEMESTRES[0].meses[SEMESTRES[0].meses.length - 1]
      } else {
        mesInicioEM = semestre.meses[0]
        mesFinEM = semestre.meses[semestre.meses.length - 1]
      }
      break
    case 'anual':
      mesInicioEM = 1
      mesFinEM = 12
      break
  }

  // Calcular fechas para M.A. (desde inicio del año hasta el día anterior al período actual)
  const fechaInicioMA = `${vigencia}-01-01`
  const fechaFinMA = mesInicioEM > 1
    ? `${vigencia}-${String(mesInicioEM - 1).padStart(2, '0')}-${new Date(vigencia, mesInicioEM - 1, 0).getDate()}`
    : '' // Si es enero, no hay meses anteriores

  // Calcular fechas para E.M. (período actual)
  const fechaInicioEM = `${vigencia}-${String(mesInicioEM).padStart(2, '0')}-01`
  const ultimoDiaMes = new Date(vigencia, mesFinEM, 0).getDate()
  const fechaFinEM = `${vigencia}-${String(mesFinEM).padStart(2, '0')}-${ultimoDiaMes}`

  return { fechaInicioMA, fechaFinMA, fechaInicioEM, fechaFinEM }
}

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

export default function ReporteModificacionesPresupuesto({ tipo }: ReporteModificacionesPresupuestoProps) {
  const { vigenciaActual } = useVigenciaContext()
  const vigenciaAnio: number = vigenciaActual && typeof vigenciaActual === 'object'
    ? vigenciaActual.anio
    : (typeof vigenciaActual === 'number' ? vigenciaActual : 0) // Sin fallback a fecha del sistema

  const [reporte, setReporte] = useState<ReporteModificaciones | null>(null)
  const [cargando, setCargando] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const [exportando, setExportando] = useState(false)

  // Filtros de período
  const [tipoPeriodo, setTipoPeriodo] = useState<TipoPeriodo>('mensual')
  const [valorPeriodo, setValorPeriodo] = useState<number>(new Date().getMonth() + 1) // Mes actual

  // Control de expansión de rubros
  const [expandidos, setExpandidos] = useState<Set<string>>(new Set())

  // Obtener opciones según el tipo de período
  const opcionesPeriodo = useMemo(() => {
    switch (tipoPeriodo) {
      case 'mensual':
        return MESES.map(m => ({ value: m.value, label: m.label }))
      case 'trimestral':
        return TRIMESTRES.map(t => ({ value: t.value, label: t.label }))
      case 'semestral':
        return SEMESTRES.map(s => ({ value: s.value, label: s.label }))
      case 'anual':
        return [{ value: 1, label: `Año ${vigenciaAnio}` }]
    }
  }, [tipoPeriodo, vigenciaAnio])

  // Resetear valor de período cuando cambia el tipo
  useEffect(() => {
    if (tipoPeriodo === 'anual') {
      setValorPeriodo(1)
    } else if (tipoPeriodo === 'mensual') {
      setValorPeriodo(new Date().getMonth() + 1)
    } else if (tipoPeriodo === 'trimestral') {
      setValorPeriodo(Math.ceil((new Date().getMonth() + 1) / 3))
    } else if (tipoPeriodo === 'semestral') {
      setValorPeriodo(new Date().getMonth() < 6 ? 1 : 2)
    }
  }, [tipoPeriodo])

  // Obtener descripción del período
  const descripcionPeriodo = useMemo(() => {
    const fechas = obtenerFechasPeriodo(tipoPeriodo, valorPeriodo, vigenciaAnio)
    const opcion = opcionesPeriodo.find(o => o.value === valorPeriodo)

    if (tipoPeriodo === 'anual') {
      return `Año completo ${vigenciaAnio}`
    }

    return opcion?.label || ''
  }, [tipoPeriodo, valorPeriodo, vigenciaAnio, opcionesPeriodo])

  // Cargar reporte
  const cargarReporte = async () => {
    setCargando(true)
    setError(null)

    try {
      const fechas = obtenerFechasPeriodo(tipoPeriodo, valorPeriodo, vigenciaAnio)

      // Pasar los 4 parámetros de fecha para separar M.A. y E.M.
      // El backend ahora soporta dos consultas separadas
      const data = await reportesService.obtenerReporteModificaciones(
        tipo,
        vigenciaAnio,
        fechas.fechaFinMA ? fechas.fechaInicioMA : undefined,  // M.A. inicio (solo si hay período anterior)
        fechas.fechaFinMA || undefined,                         // M.A. fin
        fechas.fechaInicioEM,                                   // E.M. inicio
        fechas.fechaFinEM                                       // E.M. fin
      )
      setReporte(data)

      // Expandir rubros de nivel 1 y 2 por defecto
      const nivel1y2 = new Set(
        data.rubros
          .filter(r => r.nivel <= 2)
          .map(r => r.codigo)
      )
      setExpandidos(nivel1y2)
    } catch (err: unknown) {
      const errorMsg = err instanceof Error ? err.message : 'Error al cargar el reporte'
      setError(errorMsg)
    } finally {
      setCargando(false)
    }
  }

  useEffect(() => {
    cargarReporte()
  }, [tipo, vigenciaAnio])

  // Toggle expansión de un rubro
  const toggleExpansion = (codigo: string) => {
    setExpandidos(prev => {
      const newSet = new Set(prev)
      if (newSet.has(codigo)) {
        newSet.delete(codigo)
      } else {
        newSet.add(codigo)
      }
      return newSet
    })
  }

  // Expandir todos los rubros
  const expandirTodo = () => {
    if (!reporte) return
    const todosLosCodigos = new Set(reporte.rubros.map(r => r.codigo))
    setExpandidos(todosLosCodigos)
  }

  // Contraer todos los rubros
  const contraerTodo = () => {
    setExpandidos(new Set())
  }

  // Verificar si un rubro tiene hijos
  const tieneHijos = (codigo: string, rubros: RubroModificacion[]): boolean => {
    return rubros.some(r => r.codigo.startsWith(codigo + '.') && r.codigo !== codigo)
  }

  // Verificar si un rubro debe mostrarse (su padre está expandido)
  const esVisible = (codigo: string): boolean => {
    const partes = codigo.split('.')
    if (partes.length <= 1) return true

    // Verificar que todos los ancestros estén expandidos
    for (let i = 1; i < partes.length; i++) {
      const ancestro = partes.slice(0, i).join('.')
      if (!expandidos.has(ancestro)) return false
    }
    return true
  }

  if (cargando && !reporte) {
    return (
      <Card className="border-pres-border shadow-sm bg-pres-bg-card transition-colors">
        <CardContent className="p-8 text-center">
          <RefreshCw className="h-8 w-8 animate-spin mx-auto text-blue-600" />
          <p className="mt-4 text-pres-text-secondary transition-colors">Cargando reporte...</p>
        </CardContent>
      </Card>
    )
  }

  if (error) {
    return (
      <Card className="border-red-200 dark:border-red-800 shadow-sm bg-pres-bg-card transition-colors">
        <CardContent className="p-8 text-center">
          <p className="text-red-600 dark:text-red-400">{error}</p>
          <Button onClick={cargarReporte} className="mt-4">
            Reintentar
          </Button>
        </CardContent>
      </Card>
    )
  }

  // Variable para determinar si es gastos
  const esGastos = tipo === 'gastos'

  // Función para obtener traslados con formato correcto
  const getTraslados = (rubro: RubroModificacion) => {
    if (!rubro.traslados) {
      return { creditos: 0, contracreditos: 0 }
    }
    // El backend devuelve formato con creditos y contracreditos directos
    return {
      creditos: typeof rubro.traslados.creditos === 'object'
        ? (rubro.traslados.creditos as { total: number }).total
        : (rubro.traslados.creditos || 0),
      contracreditos: typeof rubro.traslados.contracreditos === 'object'
        ? (rubro.traslados.contracreditos as { total: number }).total
        : (rubro.traslados.contracreditos || 0)
    }
  }

  return (
    <Card className="border-pres-border shadow-sm bg-pres-bg-card print:shadow-none print:border-none transition-colors">
      <CardHeader className="pb-4 print:pb-2">
        <div className="flex items-start justify-between">
          <div>
            <CardTitle className="text-xl font-bold text-pres-text transition-colors">
              Reporte de Ejecución Presupuestal de {esGastos ? 'Gastos' : 'Ingresos'}
            </CardTitle>
            <CardDescription className="text-pres-text-secondary transition-colors">
              Detalle de modificaciones y apropiación final.
            </CardDescription>
          </div>
          <div className="flex gap-2 print:hidden">
            <Button variant="outline" onClick={() => window.print()}>
              <Printer className="h-4 w-4 mr-2" />
              Imprimir
            </Button>
            <Button
              onClick={async () => {
                setExportando(true)
                try {
                  let mesHasta = valorPeriodo
                  if (tipoPeriodo === 'trimestral') mesHasta = valorPeriodo * 3
                  else if (tipoPeriodo === 'semestral') mesHasta = valorPeriodo * 6
                  else if (tipoPeriodo === 'anual') mesHasta = 12
                  toast.info('Generando reporte...', { description: 'Por favor espere' })
                  await reportesService.exportarExcel(tipo, vigenciaAnio, mesHasta)
                  toast.success('Reporte exportado', { description: 'Archivo descargado correctamente' })
                } catch (err) {
                  logger.error('Error:', err)
                  toast.error('Error al exportar')
                } finally {
                  setExportando(false)
                }
              }}
              disabled={exportando}
              className="bg-blue-600 hover:bg-blue-700"
            >
              <Download className={cn("h-4 w-4 mr-2", exportando && "animate-pulse")} />
              {exportando ? 'Exportando...' : 'Exportar'}
            </Button>
          </div>
        </div>
      </CardHeader>

      <CardContent className="space-y-6">
        {/* Filtros de Período */}
        <div className="flex flex-wrap items-end gap-4 p-4 bg-pres-bg-inset rounded-lg border border-pres-border dark:border-pres-border">
          <div className="flex-1 min-w-[180px]">
            <label className="text-sm font-medium text-pres-text-secondary transition-colors mb-1 block">
              <Calendar className="h-4 w-4 inline mr-1" />
              Tipo de Período
            </label>
            <Select value={tipoPeriodo} onValueChange={(v) => setTipoPeriodo(v as TipoPeriodo)}>
              <SelectTrigger className="h-10">
                <SelectValue placeholder="Seleccionar tipo" />
              </SelectTrigger>
              <SelectContent>
                <SelectItem value="mensual">Mensual</SelectItem>
                <SelectItem value="trimestral">Trimestral</SelectItem>
                <SelectItem value="semestral">Semestral</SelectItem>
                <SelectItem value="anual">Anual</SelectItem>
              </SelectContent>
            </Select>
          </div>

          <div className="flex-1 min-w-[220px]">
            <label className="text-sm font-medium text-pres-text-secondary transition-colors mb-1 block">Período</label>
            <Select
              value={String(valorPeriodo)}
              onValueChange={(v) => setValorPeriodo(Number(v))}
              disabled={tipoPeriodo === 'anual'}
            >
              <SelectTrigger className="h-10">
                <SelectValue placeholder="Seleccionar período" />
              </SelectTrigger>
              <SelectContent>
                {opcionesPeriodo.map(op => (
                  <SelectItem key={op.value} value={String(op.value)}>
                    {op.label}
                  </SelectItem>
                ))}
              </SelectContent>
            </Select>
          </div>

          <Button
            onClick={cargarReporte}
            disabled={cargando}
            className="h-10 bg-blue-600 hover:bg-blue-700"
          >
            <Filter className="h-4 w-4 mr-2" />
            Generar Reporte
          </Button>
        </div>

        {/* Información del período y botones de expansión */}
        <div className="flex items-center justify-between gap-2 text-sm text-pres-text-secondary bg-pres-bg-inset p-3 rounded-lg border border-pres-border transition-colors">
          <div className="flex items-center gap-2">
            <Calendar className="h-4 w-4 text-blue-600 dark:text-blue-400" />
            <span>
              <strong>Período:</strong> {descripcionPeriodo} |
              <strong className="ml-2">M.A.</strong> = Acumulado meses anteriores |
              <strong className="ml-2">E.M.</strong> = Este {tipoPeriodo === 'mensual' ? 'mes' : 'período'}
            </span>
          </div>
          <div className="flex gap-2 print:hidden">
            <Button
              variant="outline"
              size="sm"
              onClick={expandirTodo}
              className="h-8 text-xs"
              title="Expandir todos los rubros"
            >
              <Maximize2 className="h-3 w-3 mr-1" />
              Expandir
            </Button>
            <Button
              variant="outline"
              size="sm"
              onClick={contraerTodo}
              className="h-8 text-xs"
              title="Contraer todos los rubros"
            >
              <Minimize2 className="h-3 w-3 mr-1" />
              Contraer
            </Button>
          </div>
        </div>

        {/* Tabla del Reporte */}
        <div className="overflow-x-auto">
          <table className="w-full border-collapse text-[11px] print:text-[9px]">
            <thead>
              {/* Fila principal */}
              <tr className="bg-slate-700 text-white">
                <th rowSpan={2} className="p-2 border border-slate-600 text-center font-semibold w-24">
                  ARTÍCULO
                </th>
                <th rowSpan={2} className="p-2 border border-slate-600 text-center font-semibold">
                  Descripción
                </th>
                <th rowSpan={2} className="p-2 border border-slate-600 text-center font-semibold w-28">
                  Apropiación<br />Inicial
                </th>
                {/* Modificaciones */}
                <th colSpan={esGastos ? 12 : 6} className="p-2 border border-slate-600 text-center font-semibold bg-slate-600">
                  Modificaciones
                </th>
                <th rowSpan={2} className="p-2 border border-slate-600 text-center font-semibold w-28 bg-green-700">
                  Apropiación<br />Final
                </th>
              </tr>
              {/* Sub-encabezados de grupos */}
              <tr className="bg-slate-600 text-white text-[10px]">
                <th colSpan={3} className="p-1 border border-slate-500 text-center bg-blue-600">Adiciones</th>
                <th colSpan={3} className="p-1 border border-slate-500 text-center bg-orange-600">Reducciones</th>
                {esGastos && (
                  <>
                    <th colSpan={3} className="p-1 border border-slate-500 text-center bg-teal-600">Créditos</th>
                    <th colSpan={3} className="p-1 border border-slate-500 text-center bg-purple-600">ContraCréditos</th>
                  </>
                )}
              </tr>
              {/* Sub-sub-encabezados M.A., E.M., TOTAL */}
              <tr className="bg-pres-bg-inset text-[9px]">
                <th colSpan={3} className="border border-pres-border"></th>
                {/* Adiciones */}
                <th className="p-1 border border-pres-border text-center text-blue-700 dark:text-blue-400 bg-blue-50 dark:bg-pres-bg-card w-20">M.A.</th>
                <th className="p-1 border border-pres-border text-center text-blue-700 dark:text-blue-400 bg-blue-50 dark:bg-pres-bg-card w-20">E.M.</th>
                <th className="p-1 border border-pres-border text-center text-blue-800 dark:text-blue-300 font-bold bg-blue-100 dark:bg-pres-bg-card w-20">TOTAL</th>
                {/* Reducciones */}
                <th className="p-1 border border-pres-border text-center text-orange-700 dark:text-orange-400 bg-orange-50 dark:bg-pres-bg-card w-20">M.A.</th>
                <th className="p-1 border border-pres-border text-center text-orange-700 dark:text-orange-400 bg-orange-50 dark:bg-pres-bg-card w-20">E.M.</th>
                <th className="p-1 border border-pres-border text-center text-orange-800 dark:text-orange-300 font-bold bg-orange-100 dark:bg-pres-bg-card w-20">TOTAL</th>
                {/* Créditos - Solo gastos */}
                {esGastos && (
                  <>
                    <th className="p-1 border border-pres-border text-center text-teal-700 dark:text-teal-400 bg-teal-50 dark:bg-pres-bg-card w-20">M.A.</th>
                    <th className="p-1 border border-pres-border text-center text-teal-700 dark:text-teal-400 bg-teal-50 dark:bg-pres-bg-card w-20">E.M.</th>
                    <th className="p-1 border border-pres-border text-center text-teal-800 dark:text-teal-300 font-bold bg-teal-100 dark:bg-pres-bg-card w-20">TOTAL</th>
                  </>
                )}
                {/* Contracréditos - Solo gastos */}
                {esGastos && (
                  <>
                    <th className="p-1 border border-pres-border text-center text-purple-700 dark:text-purple-400 bg-purple-50 dark:bg-pres-bg-card w-20">M.A.</th>
                    <th className="p-1 border border-pres-border text-center text-purple-700 dark:text-purple-400 bg-purple-50 dark:bg-pres-bg-card w-20">E.M.</th>
                    <th className="p-1 border border-pres-border text-center text-purple-800 dark:text-purple-300 font-bold bg-purple-100 dark:bg-pres-bg-card w-20">TOTAL</th>
                  </>
                )}
                <th className="border border-pres-border bg-green-50 dark:bg-pres-bg-card"></th>
              </tr>
            </thead>
            <tbody>
              {reporte?.rubros.filter(r => esVisible(r.codigo)).map((rubro) => {
                const tieneSubRubros = tieneHijos(rubro.codigo, reporte.rubros)
                const estaExpandido = expandidos.has(rubro.codigo)

                return (
                  <tr
                    key={rubro.id}
                    className={cn(
                      "hover:bg-pres-bg-inset transition-colors",
                      rubro.tipo === 'A' && "bg-pres-bg-inset font-medium",
                      rubro.nivel === 1 && "bg-pres-bg-inset font-bold"
                    )}
                  >
                    {/* Código */}
                    <td className="p-2 border border-pres-border text-pres-text-secondary font-mono transition-colors">
                      {rubro.codigo}
                    </td>

                    {/* Nombre */}
                    <td className="p-2 border border-pres-border transition-colors">
                      <div
                        className="flex items-center gap-1 cursor-pointer print:cursor-default"
                        onClick={() => tieneSubRubros && toggleExpansion(rubro.codigo)}
                      >
                        {tieneSubRubros && (
                          <span className="text-pres-text-muted print:hidden transition-colors">
                            {estaExpandido ? (
                              <ChevronDown className="h-3 w-3" />
                            ) : (
                              <ChevronRight className="h-3 w-3" />
                            )}
                          </span>
                        )}
                        <span className={cn(
                          rubro.tipo === 'A' ? "text-pres-text" : "text-pres-text-secondary"
                        )}>
                          {rubro.nombre}
                        </span>
                      </div>
                    </td>

                    {/* Apropiación Inicial */}
                    <td className="p-2 border border-pres-border text-right font-mono text-pres-text-secondary transition-colors">
                      {formatCurrency(rubro.presupuesto_inicial)}
                    </td>

                    {/* Adiciones */}
                    <td className="p-2 border border-pres-border text-right font-mono text-blue-600 dark:text-blue-400 bg-blue-50/30 dark:bg-transparent transition-colors">
                      {formatCurrencyCompact(rubro.adiciones.ma)}
                    </td>
                    <td className="p-2 border border-pres-border text-right font-mono text-blue-600 dark:text-blue-400 bg-blue-50/30 dark:bg-transparent transition-colors">
                      {formatCurrencyCompact(rubro.adiciones.em)}
                    </td>
                    <td className={cn(
                      "p-2 border border-pres-border text-right font-mono font-semibold bg-blue-50/30 dark:bg-transparent",
                      rubro.adiciones.total > 0 ? "text-blue-700 dark:text-blue-300" : "text-pres-text-muted"
                    )}>
                      {formatCurrencyCompact(rubro.adiciones.total)}
                    </td>

                    {/* Reducciones */}
                    <td className="p-2 border border-pres-border text-right font-mono text-orange-600 dark:text-orange-400 bg-orange-50/30 dark:bg-transparent transition-colors">
                      {formatCurrencyCompact(rubro.reducciones.ma)}
                    </td>
                    <td className="p-2 border border-pres-border text-right font-mono text-orange-600 dark:text-orange-400 bg-orange-50/30 dark:bg-transparent transition-colors">
                      {formatCurrencyCompact(rubro.reducciones.em)}
                    </td>
                    <td className={cn(
                      "p-2 border border-pres-border text-right font-mono font-semibold bg-orange-50/30 dark:bg-transparent",
                      rubro.reducciones.total > 0 ? "text-orange-700 dark:text-orange-300" : "text-pres-text-muted"
                    )}>
                      {formatCurrencyCompact(rubro.reducciones.total)}
                    </td>

                    {/* Créditos - Solo gastos */}
                    {esGastos && (
                      <>
                        <td className="p-2 border border-pres-border text-right font-mono text-teal-600 dark:text-teal-400 bg-teal-50/30 dark:bg-transparent transition-colors">$0</td>
                        <td className="p-2 border border-pres-border text-right font-mono text-teal-600 dark:text-teal-400 bg-teal-50/30 dark:bg-transparent transition-colors">$0</td>
                        <td className="p-2 border border-pres-border text-right font-mono font-semibold text-teal-700 dark:text-teal-300 bg-teal-100/50 dark:bg-transparent transition-colors">
                          {formatCurrencyCompact(getTraslados(rubro).creditos)}
                        </td>
                      </>
                    )}

                    {/* Contracréditos - Solo gastos */}
                    {esGastos && (
                      <>
                        <td className="p-2 border border-pres-border text-right font-mono text-purple-600 dark:text-purple-400 bg-purple-50/30 dark:bg-transparent transition-colors">$0</td>
                        <td className="p-2 border border-pres-border text-right font-mono text-purple-600 dark:text-purple-400 bg-purple-50/30 dark:bg-transparent transition-colors">$0</td>
                        <td className="p-2 border border-pres-border text-right font-mono font-semibold text-purple-700 dark:text-purple-300 bg-purple-100/50 dark:bg-transparent transition-colors">
                          {formatCurrencyCompact(getTraslados(rubro).contracreditos)}
                        </td>
                      </>
                    )}

                    {/* Apropiación Final */}
                    <td className="p-2 border border-pres-border text-right font-mono font-bold text-green-700 dark:text-green-400 bg-green-50 dark:bg-transparent transition-colors">
                      {formatCurrency(rubro.presupuesto_modificado)}
                    </td>
                  </tr>
                )
              })}
            </tbody>
          </table>
        </div>

        {/* Pie con totales */}
        {reporte?.totales && (
          <div className="flex flex-wrap justify-end gap-4 p-4 bg-pres-bg-inset rounded-lg border border-pres-border print:bg-white transition-colors">
            <div className="text-right">
              <p className="text-[10px] text-pres-text-muted transition-colors">Apropiación Inicial</p>
              <p className="text-sm font-bold text-pres-text transition-colors">
                {formatCurrency(reporte.totales.presupuesto_inicial)}
              </p>
            </div>
            <div className="text-right">
              <p className="text-[10px] text-blue-600 dark:text-blue-400">Total Adiciones</p>
              <p className="text-sm font-bold text-blue-700 dark:text-blue-300">
                {formatCurrency(reporte.totales.total_adiciones)}
              </p>
            </div>
            <div className="text-right">
              <p className="text-[10px] text-orange-600 dark:text-orange-400">Total Reducciones</p>
              <p className="text-sm font-bold text-orange-700 dark:text-orange-300">
                {formatCurrency(reporte.totales.total_reducciones)}
              </p>
            </div>
            {esGastos && reporte.totales.total_creditos !== undefined && (
              <div className="text-right">
                <p className="text-[10px] text-teal-600 dark:text-teal-400">Total Créditos</p>
                <p className="text-sm font-bold text-teal-700 dark:text-teal-300">
                  {formatCurrency(reporte.totales.total_creditos)}
                </p>
              </div>
            )}
            {esGastos && reporte.totales.total_contracreditos !== undefined && (
              <div className="text-right">
                <p className="text-[10px] text-purple-600 dark:text-purple-400">Total Contracréditos</p>
                <p className="text-sm font-bold text-purple-700 dark:text-purple-300">
                  {formatCurrency(reporte.totales.total_contracreditos)}
                </p>
              </div>
            )}
            <div className="text-right border-l-2 border-green-500 dark:border-green-600 pl-4">
              <p className="text-[10px] text-green-600 dark:text-green-400">Apropiación Final</p>
              <p className="text-sm font-bold text-green-700 dark:text-green-300">
                {formatCurrency(reporte.totales.presupuesto_modificado)}
              </p>
            </div>
          </div>
        )}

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
            font-size: 8px !important;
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
