/**
 * PrestacionesPage — Hub de prestaciones sociales.
 * - Tab "Individuales": historial de liquidaciones individuales (retiro / período activo)
 * - Tab "Colectivas": periodos masivos que aplican a todos los empleados activos
 *   (prima de servicios, prima de navidad, cesantías, intereses a las cesantías)
 *
 * Decreto 1045/1978 — Régimen de prestaciones sociales del sector público colombiano
 */

import React, { useState, useMemo } from 'react'
import { useNavigate } from 'react-router-dom'
import {
  Plus, RefreshCw, FileText, Users, DollarSign, Briefcase,
  CheckCircle, Banknote, XCircle, Eye, Calculator, Info,
} from 'lucide-react'

import { Button } from '@/components/ui/button'
import { Badge } from '@/components/ui/badge'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select'
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from '@/components/ui/table'
import { Alert, AlertDescription } from '@/components/ui/alert'
import { Label } from '@/components/ui/label'
import { Input } from '@/components/ui/input'
import { Tabs, TabsContent, TabsList, TabsTrigger } from '@/components/ui/tabs'
import {
  Dialog,
  DialogContent,
  DialogFooter,
  DialogHeader,
  DialogTitle,
} from '@/components/ui/dialog'

import { useVigenciaContext } from '@/contexts/VigenciaContextDefinition'
import {
  useHistorialLiquidaciones,
  useEliminarLiquidacion,
  useAprobarLiquidacion,
  usePagarLiquidacion,
  useAnularLiquidacion,
  useDetalleLiquidacion,
  usePeriodosColectivos,
  useCrearPeriodoColectivo,
  useCalcularPeriodoColectivo,
  useAprobarPeriodoColectivo,
  useRecalcularLiquidacion,
  useComprobanteEgresoLiquidacion,
  TIPOS_PRESTACIONES_COLECTIVAS,
} from '../hooks/usePrestaciones'
import ComprobanteEgresoUniversal from '@/components/shared/comprobante-egreso/ComprobanteEgresoUniversal'
import type { ComprobanteEgresoData } from '@/components/shared/comprobante-egreso/comprobante-egreso.types'
import type { EstadoLiquidacion, TipoLiquidacion, PeriodoNomina, TipoNomina } from '../types'
import { formatISODate } from '@/utils/dateUtils'

// ── Helpers ─────────────────────────────────────────────────────────────────

const COP = new Intl.NumberFormat('es-CO', { style: 'currency', currency: 'COP', maximumFractionDigits: 2 })
const formatMoneda = (v: number) => COP.format(v)

const formatFecha = (f?: string) =>
  f ? formatISODate(f, { day: '2-digit', month: 'short', year: 'numeric' }) : '—'

const LABEL_TIPO: Record<TipoLiquidacion, string> = {
  por_periodo_activo: 'Pago por Período',
  definitiva: 'Retiro Definitivo',
  parcial: 'Parcial',
  retiro: 'Retiro',
}

const LABEL_ESTADO: Record<EstadoLiquidacion, string> = {
  borrador: 'Borrador',
  aprobada: 'Aprobada',
  en_pago: 'En Pago',
  pagada: 'Pagada',
  anulada: 'Anulada',
}

const BADGE_ESTADO: Record<EstadoLiquidacion, string> = {
  borrador: 'bg-yellow-100 text-yellow-800 border-yellow-200 dark:bg-yellow-900/30 dark:text-yellow-300 dark:border-yellow-700',
  aprobada: 'bg-blue-100 text-blue-800 border-blue-200 dark:bg-blue-900/30 dark:text-blue-300 dark:border-blue-700',
  en_pago:  'bg-cyan-100 text-cyan-800 border-cyan-200 dark:bg-cyan-900/30 dark:text-cyan-300 dark:border-cyan-700',
  pagada:   'bg-green-100 text-green-800 border-green-200 dark:bg-green-900/30 dark:text-green-300 dark:border-green-700',
  anulada:  'bg-red-100 text-red-800 border-red-200 dark:bg-red-900/30 dark:text-red-300 dark:border-red-700',
}

const BADGE_TIPO: Record<string, string> = {
  por_periodo_activo: 'bg-purple-100 text-purple-800 border-purple-200 dark:bg-purple-900/30 dark:text-purple-300 dark:border-purple-700',
  definitiva:         'bg-orange-100 text-orange-800 border-orange-200 dark:bg-orange-900/30 dark:text-orange-300 dark:border-orange-700',
}

const BADGE_PRESTACION: Record<string, string> = {
  'Prima vac.':  'bg-purple-100 text-purple-700 border-purple-200 dark:bg-purple-900/30 dark:text-purple-300 dark:border-purple-700',
  'Bonif. srv.': 'bg-indigo-100 text-indigo-700 border-indigo-200 dark:bg-indigo-900/30 dark:text-indigo-300 dark:border-indigo-700',
  'Bonif. rec.': 'bg-violet-100 text-violet-700 border-violet-200 dark:bg-violet-900/30 dark:text-violet-300 dark:border-violet-700',
  'Vacaciones':  'bg-sky-100 text-sky-700 border-sky-200 dark:bg-sky-900/30 dark:text-sky-300 dark:border-sky-700',
  'Prima serv.': 'bg-teal-100 text-teal-700 border-teal-200 dark:bg-teal-900/30 dark:text-teal-300 dark:border-teal-700',
  'Prima nav.':  'bg-emerald-100 text-emerald-700 border-emerald-200 dark:bg-emerald-900/30 dark:text-emerald-300 dark:border-emerald-700',
  'Cesantías':   'bg-amber-100 text-amber-700 border-amber-200 dark:bg-amber-900/30 dark:text-amber-300 dark:border-amber-700',
  'Int. ces.':   'bg-orange-100 text-orange-700 border-orange-200 dark:bg-orange-900/30 dark:text-orange-300 dark:border-orange-700',
  default:       'bg-gray-100 text-gray-700 border-gray-200 dark:bg-gray-700/50 dark:text-gray-300 dark:border-gray-600',
}

// ── Colectivas helpers ───────────────────────────────────────────────────────

// Mes de pago estándar por tipo (normativa colombiana sector público)
const MES_PAGO_POR_TIPO: Record<string, number> = {
  prima_servicios:      7,   // Julio (Decreto 1042/1978 Art. 59)
  prima_navidad:       12,   // Diciembre (Decreto 330/2018)
  cesantias:           12,   // Diciembre (Ley 50/1990)
  intereses_cesantias: 12,   // Diciembre (pago antes del 31 enero)
}

const LABEL_TIPO_COLECTIVO: Record<string, string> = {
  prima_servicios:      'Prima de Servicios',
  prima_navidad:        'Prima de Navidad',
  cesantias:            'Cesantías',
  intereses_cesantias:  'Intereses Cesantías',
  vacaciones:           'Vacaciones',
}

const DESCRIPCION_TIPO_COLECTIVO: Record<string, string> = {
  prima_servicios:      'Prima de servicios — 15 días de salario proporcional al período jul→jun. Decreto 1042/1978, Art. 59.',
  prima_navidad:        'Prima de navidad — proporcional a días laborados en el año (ene→nov). Decreto 330/2018.',
  cesantias:            'Cesantías — 1 mes de salario por año trabajado. Se consignan al fondo antes del 14 de febrero. Ley 50/1990.',
  intereses_cesantias:  'Intereses a las cesantías — 12% anual sobre el saldo de cesantías. Se pagan directamente al empleado antes del 31 de enero.',
  vacaciones:           'Vacaciones — 15 días hábiles por año de servicio. Decreto Ley 1045/1978.',
}

/** Auto-rellena fechas de causación según normativa colombiana */
function fechasPorTipo(tipo: string, anio: number): { fecha_inicio: string; fecha_fin: string } | null {
  switch (tipo) {
    case 'prima_servicios':
      return { fecha_inicio: `${anio - 1}-07-01`, fecha_fin: `${anio}-06-30` }
    case 'prima_navidad':
      return { fecha_inicio: `${anio}-01-01`, fecha_fin: `${anio}-11-30` }
    case 'cesantias':
      return { fecha_inicio: `${anio}-01-01`, fecha_fin: `${anio}-12-31` }
    case 'intereses_cesantias':
      return { fecha_inicio: `${anio}-01-01`, fecha_fin: `${anio}-12-31` }
    default:
      return null
  }
}

// Badge por estado de periodo colectivo
const BADGE_PERIODO_ESTADO: Record<string, string> = {
  borrador:   'bg-yellow-100 text-yellow-800 border-yellow-200',
  calculado:  'bg-blue-100 text-blue-800 border-blue-200',
  aprobado:   'bg-green-100 text-green-800 border-green-200',
  cerrado:    'bg-gray-100 text-gray-700 border-gray-200',
  anulado:    'bg-red-100 text-red-800 border-red-200',
}

const LABEL_PERIODO_ESTADO: Record<string, string> = {
  borrador:  'Borrador',
  calculado: 'Calculado',
  aprobado:  'Aprobado',
  cerrado:   'Cerrado',
  anulado:   'Anulado',
}

// ── Form type para creación de periodo colectivo ─────────────────────────────

type FormColectivo = {
  tipo_periodo: string
  mes: number
  fecha_inicio: string
  fecha_fin: string
  fecha_pago: string
}

const FORM_COLECTIVO_INICIAL: FormColectivo = {
  tipo_periodo: 'prima_servicios',
  mes: 7,
  fecha_inicio: '',
  fecha_fin: '',
  fecha_pago: '',
}

// ── Component ────────────────────────────────────────────────────────────────

export const PrestacionesPage: React.FC = () => {
  const navigate = useNavigate()
  const { vigenciaActual } = useVigenciaContext()
  const vigenciaAnio = vigenciaActual?.anio ?? new Date().getFullYear()

  // ── Estado Individuales ──────────────────────────────────────────────────
  const ALL = '__all__'
  const [filtroTipo, setFiltroTipo] = useState<string>(ALL)
  const [filtroEstado, setFiltroEstado] = useState<string>(ALL)
  const [filtroEmpleadoId, setFiltroEmpleadoId] = useState<string>(ALL)
  const [detalleId, setDetalleId] = useState<number | null>(null)

  const filtros = useMemo(() => ({
    ...(filtroTipo !== ALL ? { tipo: filtroTipo } : {}),
    ...(filtroEstado !== ALL ? { estado: filtroEstado } : {}),
    ...(filtroEmpleadoId !== ALL ? { empleado_id: Number(filtroEmpleadoId) } : {}),
  // eslint-disable-next-line react-hooks/exhaustive-deps
  }), [filtroTipo, filtroEstado, filtroEmpleadoId])

  const { data: liquidaciones = [], isLoading, isError, refetch } = useHistorialLiquidaciones(filtros)
  const eliminarMutation = useEliminarLiquidacion()
  const aprobarMutation = useAprobarLiquidacion()
  const pagarMutation = usePagarLiquidacion()
  const anularMutation = useAnularLiquidacion()
  const recalcularMutation = useRecalcularLiquidacion()
  const { data: detalleLiq } = useDetalleLiquidacion(detalleId)

  // ── Comprobante de egreso individual ─────────────────────────────────────
  const [comprobanteEgresoLiqId, setComprobanteEgresoLiqId] = useState<number | null>(null)
  const [showComprobanteEgreso, setShowComprobanteEgreso] = useState(false)
  const { data: ceData } = useComprobanteEgresoLiquidacion(
    comprobanteEgresoLiqId,
    showComprobanteEgreso && comprobanteEgresoLiqId !== null,
  )

  const comprobanteActual = ceData?.comprobantes?.[0] as ComprobanteEgresoData | undefined

  const isMutating = eliminarMutation.isPending || aprobarMutation.isPending || pagarMutation.isPending || anularMutation.isPending || recalcularMutation.isPending

  const empleadosUnicos = useMemo(() => {
    const mapa = new Map<number, string>()
    liquidaciones.forEach((l) => {
      if (l.empleado_id && !mapa.has(l.empleado_id)) {
        mapa.set(l.empleado_id, l.empleado_nombre ?? `Empleado ${l.empleado_id}`)
      }
    })
    return Array.from(mapa.entries()).map(([id, nombre]) => ({ id, nombre }))
  }, [liquidaciones])

  const totalPagadoPeriodo = liquidaciones
    .filter((l) => l.tipo === 'por_periodo_activo')
    .reduce((s, l) => s + (l.total_neto ?? 0), 0)

  const totalPagadoRetiro = liquidaciones
    .filter((l) => l.tipo === 'definitiva')
    .reduce((s, l) => s + (l.total_neto ?? 0), 0)

  const cantidadPendientes = liquidaciones.filter((l) => l.estado === 'borrador').length

  const limpiarFiltros = () => {
    setFiltroTipo(ALL)
    setFiltroEstado(ALL)
    setFiltroEmpleadoId(ALL)
  }

  // ── Estado Colectivas ────────────────────────────────────────────────────
  const [showCrearColectivo, setShowCrearColectivo] = useState(false)
  const [formColectivo, setFormColectivo] = useState<FormColectivo>(FORM_COLECTIVO_INICIAL)

  const { data: periodosColectivos, isLoading: loadingColectivos, refetch: refetchColectivos } =
    usePeriodosColectivos(vigenciaAnio)

  const crearColectivo = useCrearPeriodoColectivo()
  const calcularColectivo = useCalcularPeriodoColectivo(vigenciaAnio)
  const aprobarColectivo = useAprobarPeriodoColectivo(vigenciaAnio)

  const isMutatingColectivo =
    crearColectivo.isPending || calcularColectivo.isPending || aprobarColectivo.isPending

  const handleTipoColectivoChange = (tipo: string) => {
    const patch: Partial<FormColectivo> = { tipo_periodo: tipo }
    const mesFijo = MES_PAGO_POR_TIPO[tipo]
    if (mesFijo) patch.mes = mesFijo
    const fechas = fechasPorTipo(tipo, vigenciaAnio)
    if (fechas) {
      patch.fecha_inicio = fechas.fecha_inicio
      patch.fecha_fin = fechas.fecha_fin
    }
    setFormColectivo((f) => ({ ...f, ...patch }))
  }

  const handleCrearColectivo = () => {
    if (!vigenciaActual) return
    crearColectivo.mutate(
      {
        empresa_id: vigenciaActual.empresa_id ?? 0,
        tipo_periodo: formColectivo.tipo_periodo as TipoNomina,
        anio: vigenciaAnio,
        mes: formColectivo.mes,
        fecha_inicio: formColectivo.fecha_inicio,
        fecha_fin: formColectivo.fecha_fin,
        ...(formColectivo.fecha_pago ? { fecha_pago: formColectivo.fecha_pago } : {}),
      },
      {
        onSuccess: () => {
          setShowCrearColectivo(false)
          setFormColectivo(FORM_COLECTIVO_INICIAL)
        },
      },
    )
  }

  const mesBloqueado = formColectivo.tipo_periodo in MES_PAGO_POR_TIPO

  // ── Render ───────────────────────────────────────────────────────────────
  return (
    <div className="space-y-6">
      {/* Encabezado */}
      <div>
        <h1 className="text-2xl font-bold text-gray-900">Prestaciones Sociales</h1>
        <p className="text-sm text-gray-500 mt-1">
          Liquidaciones individuales y pagos colectivos · Decreto 1045/1978 · Vigencia {vigenciaAnio}
        </p>
      </div>

      <Tabs defaultValue="individuales">
        <TabsList>
          <TabsTrigger value="individuales">Individuales</TabsTrigger>
          <TabsTrigger value="colectivas">Colectivas</TabsTrigger>
        </TabsList>

        {/* ═══════════════════════════════════════════════════
            TAB: INDIVIDUALES
        ════════════════════════════════════════════════════ */}
        <TabsContent value="individuales" className="space-y-6 mt-4">

          <div className="flex items-center justify-between">
            <p className="text-sm text-gray-500">
              Liquidaciones por período activo y retiro definitivo
            </p>
            <div className="flex items-center gap-2">
              <Button variant="outline" size="sm" onClick={() => refetch()} disabled={isLoading}>
                <RefreshCw className={`h-4 w-4 mr-1 ${isLoading ? 'animate-spin' : ''}`} />
                Actualizar
              </Button>
              <Button
                onClick={() => navigate('/dashboard/nomina/prestaciones/liquidar')}
                className="bg-gesprecon-primary-600 hover:bg-gesprecon-primary-700 text-white"
              >
                <Plus className="h-4 w-4 mr-2" />
                Nueva Liquidación
              </Button>
            </div>
          </div>

          {/* Tarjetas resumen */}
          <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
            <Card>
              <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
                <CardTitle className="text-sm font-medium">Total Liquidaciones</CardTitle>
                <FileText className="h-4 w-4 text-muted-foreground" />
              </CardHeader>
              <CardContent>
                <div className="text-2xl font-bold">{liquidaciones.length}</div>
                <p className="text-xs text-muted-foreground">En el período actual</p>
              </CardContent>
            </Card>

            <Card>
              <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
                <CardTitle className="text-sm font-medium">Pago por Período</CardTitle>
                <Users className="h-4 w-4 text-muted-foreground" />
              </CardHeader>
              <CardContent>
                <div className="text-xl font-bold truncate">{formatMoneda(totalPagadoPeriodo)}</div>
                <p className="text-xs text-muted-foreground">Activos — aniversario laboral</p>
              </CardContent>
            </Card>

            <Card>
              <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
                <CardTitle className="text-sm font-medium">Retiro Definitivo</CardTitle>
                <Briefcase className="h-4 w-4 text-muted-foreground" />
              </CardHeader>
              <CardContent>
                <div className="text-xl font-bold truncate">{formatMoneda(totalPagadoRetiro)}</div>
                <p className="text-xs text-muted-foreground">Liquidaciones de retiro</p>
              </CardContent>
            </Card>

            <Card>
              <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
                <CardTitle className="text-sm font-medium">Pendientes</CardTitle>
                <DollarSign className="h-4 w-4 text-muted-foreground" />
              </CardHeader>
              <CardContent>
                <div className="text-2xl font-bold">{cantidadPendientes}</div>
                <p className="text-xs text-muted-foreground">Requieren aprobación</p>
              </CardContent>
            </Card>
          </div>

          {/* Filtros */}
          <Card>
            <CardHeader className="pb-3">
              <div className="flex items-center justify-between">
                <CardTitle className="text-base">Filtros</CardTitle>
                {(filtroTipo !== ALL || filtroEstado !== ALL || filtroEmpleadoId !== ALL) && (
                  <Button variant="ghost" size="sm" onClick={limpiarFiltros} className="text-xs h-7">
                    Limpiar
                  </Button>
                )}
              </div>
            </CardHeader>
            <CardContent>
              <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
                <div className="space-y-1">
                  <Label className="text-xs text-gray-600">Tipo de liquidación</Label>
                  <Select value={filtroTipo} onValueChange={setFiltroTipo}>
                    <SelectTrigger className="h-9">
                      <SelectValue placeholder="Todos los tipos" />
                    </SelectTrigger>
                    <SelectContent>
                      <SelectItem value={ALL}>Todos los tipos</SelectItem>
                      <SelectItem value="por_periodo_activo">Pago por Período</SelectItem>
                      <SelectItem value="definitiva">Retiro Definitivo</SelectItem>
                    </SelectContent>
                  </Select>
                </div>

                <div className="space-y-1">
                  <Label className="text-xs text-gray-600">Estado</Label>
                  <Select value={filtroEstado} onValueChange={setFiltroEstado}>
                    <SelectTrigger className="h-9">
                      <SelectValue placeholder="Todos los estados" />
                    </SelectTrigger>
                    <SelectContent>
                      <SelectItem value={ALL}>Todos los estados</SelectItem>
                      <SelectItem value="borrador">Borrador</SelectItem>
                      <SelectItem value="aprobada">Aprobada</SelectItem>
                      <SelectItem value="en_pago">En Pago</SelectItem>
                      <SelectItem value="pagada">Pagada</SelectItem>
                      <SelectItem value="anulada">Anulada</SelectItem>
                    </SelectContent>
                  </Select>
                </div>

                <div className="space-y-1">
                  <Label className="text-xs text-gray-600">Empleado</Label>
                  <Select value={filtroEmpleadoId} onValueChange={setFiltroEmpleadoId}>
                    <SelectTrigger className="h-9">
                      <SelectValue placeholder="Todos los empleados" />
                    </SelectTrigger>
                    <SelectContent>
                      <SelectItem value={ALL}>Todos los empleados</SelectItem>
                      {empleadosUnicos.map((e) => (
                        <SelectItem key={e.id} value={String(e.id)}>
                          {e.nombre}
                        </SelectItem>
                      ))}
                    </SelectContent>
                  </Select>
                </div>
              </div>
            </CardContent>
          </Card>

          {/* Historial */}
          <Card>
            <CardHeader className="pb-3">
              <CardTitle className="text-base">Historial de Liquidaciones</CardTitle>
            </CardHeader>
            <CardContent>
              {isError && (
                <Alert variant="destructive" className="mb-4">
                  <AlertDescription>Error al cargar el historial. Intente actualizar.</AlertDescription>
                </Alert>
              )}

              {isLoading ? (
                <div className="flex justify-center items-center py-12">
                  <RefreshCw className="h-6 w-6 animate-spin text-gray-400" />
                </div>
              ) : liquidaciones.length === 0 ? (
                <div className="text-center py-12 text-gray-400">
                  <FileText className="h-10 w-10 mx-auto mb-3 opacity-40" />
                  <p className="text-sm font-medium">No hay liquidaciones registradas</p>
                  <p className="text-xs mt-1">
                    {filtroTipo || filtroEstado || filtroEmpleadoId
                      ? 'Pruebe ajustando los filtros'
                      : 'Cree la primera liquidación con el botón "Nueva Liquidación"'}
                  </p>
                </div>
              ) : (
                <div className="overflow-x-auto">
                  <Table>
                    <TableHeader>
                      <TableRow>
                        <TableHead>Empleado</TableHead>
                        <TableHead>Tipo</TableHead>
                        <TableHead>Período</TableHead>
                        <TableHead>Prestaciones incluidas</TableHead>
                        <TableHead className="text-right">Total neto</TableHead>
                        <TableHead>Estado</TableHead>
                        <TableHead>Fecha</TableHead>
                        <TableHead className="w-[180px]">Acciones</TableHead>
                      </TableRow>
                    </TableHeader>
                    <TableBody>
                      {liquidaciones.map((liq) => {
                        const prestacionesIncluidas = [
                          liq.prima_vacaciones      > 0 && 'Prima vac.',
                          liq.bonificacion_servicios > 0 && 'Bonif. srv.',
                          liq.bonificacion_recreacion > 0 && 'Bonif. rec.',
                          liq.vacaciones            > 0 && 'Vacaciones',
                          liq.prima_servicios        > 0 && 'Prima serv.',
                          liq.prima_navidad          > 0 && 'Prima nav.',
                          liq.cesantias             > 0 && 'Cesantías',
                          liq.intereses_cesantias    > 0 && 'Int. ces.',
                        ].filter(Boolean) as string[]

                        return (
                          <TableRow key={liq.id}>
                            <TableCell>
                              <div>
                                <div className="font-medium text-sm text-gray-900 dark:text-gray-100">
                                  {liq.empleado_nombre ?? `Empleado ${liq.empleado_id}`}
                                </div>
                                {liq.empleado_documento && (
                                  <div className="text-xs text-gray-500 dark:text-gray-400">{liq.empleado_documento}</div>
                                )}
                              </div>
                            </TableCell>

                            <TableCell>
                              <Badge
                                variant="outline"
                                className={`text-xs ${BADGE_TIPO[liq.tipo] ?? 'bg-gray-100 text-gray-700'}`}
                              >
                                {LABEL_TIPO[liq.tipo] ?? liq.tipo}
                              </Badge>
                              {liq.motivo_retiro && (
                                <div className="text-xs text-gray-400 dark:text-gray-500 mt-0.5">{liq.motivo_retiro}</div>
                              )}
                            </TableCell>

                            <TableCell className="text-xs text-gray-600 dark:text-gray-400 whitespace-nowrap">
                              {formatFecha(liq.fecha_inicio)}
                              {liq.fecha_fin && (
                                <>
                                  <br />
                                  al {formatFecha(liq.fecha_fin)}
                                </>
                              )}
                            </TableCell>

                            <TableCell>
                              <div className="flex flex-wrap gap-1">
                                {prestacionesIncluidas.length > 0
                                  ? prestacionesIncluidas.map((p) => (
                                      <Badge
                                        key={p}
                                        variant="outline"
                                        className={`text-[10px] px-1.5 py-0 h-4 font-medium ${
                                          BADGE_PRESTACION[p] ?? BADGE_PRESTACION.default
                                        }`}
                                      >
                                        {p}
                                      </Badge>
                                    ))
                                  : <span className="text-xs text-gray-400 dark:text-gray-500">—</span>}
                              </div>
                            </TableCell>

                            <TableCell className="text-right font-semibold text-sm tabular-nums">
                              {formatMoneda(liq.total_neto ?? 0)}
                            </TableCell>

                            <TableCell>
                              <Badge
                                variant="outline"
                                className={`text-xs ${BADGE_ESTADO[liq.estado] ?? ''}`}
                              >
                                {LABEL_ESTADO[liq.estado] ?? liq.estado}
                              </Badge>
                            </TableCell>

                            <TableCell className="text-xs text-gray-500 dark:text-gray-400 whitespace-nowrap">
                              {formatFecha(liq.fecha_liquidacion)}
                            </TableCell>

                            <TableCell>
                              <div className="flex items-center gap-1">
                                <Button
                                  variant="ghost"
                                  size="sm"
                                  className="h-7 w-7 p-0 text-gray-500 hover:text-gray-700"
                                  onClick={() => setDetalleId(liq.id)}
                                  title="Ver detalle"
                                >
                                  <Eye className="h-3.5 w-3.5" />
                                </Button>

                                {liq.estado === 'borrador' && (
                                  <>
                                    <Button
                                      variant="ghost"
                                      size="sm"
                                      className="h-7 text-xs text-orange-600 hover:text-orange-700 hover:bg-orange-50"
                                      disabled={isMutating}
                                      onClick={() => recalcularMutation.mutate(liq.id)}
                                      title="Recalcula los montos con los parámetros actuales"
                                    >
                                      <Calculator className="h-3.5 w-3.5 mr-1" />
                                      Recalcular
                                    </Button>
                                    <Button
                                      variant="ghost"
                                      size="sm"
                                      className="h-7 text-xs text-blue-600 hover:text-blue-700 hover:bg-blue-50"
                                      disabled={isMutating}
                                      onClick={() => aprobarMutation.mutate(liq.id)}
                                    >
                                      <CheckCircle className="h-3.5 w-3.5 mr-1" />
                                      Aprobar
                                    </Button>
                                    <Button
                                      variant="ghost"
                                      size="sm"
                                      className="h-7 text-xs text-red-600 hover:text-red-700 hover:bg-red-50"
                                      disabled={isMutating}
                                      onClick={() => eliminarMutation.mutate(liq.id)}
                                    >
                                      Eliminar
                                    </Button>
                                  </>
                                )}

                                {liq.estado === 'aprobada' && (
                                  <>
                                    <Button
                                      variant="ghost"
                                      size="sm"
                                      className="h-7 text-xs text-orange-600 hover:text-orange-700 hover:bg-orange-50"
                                      disabled={isMutating}
                                      onClick={() => recalcularMutation.mutate(liq.id)}
                                      title="Recalcula los montos con los parámetros actuales"
                                    >
                                      <Calculator className="h-3.5 w-3.5 mr-1" />
                                      Recalcular
                                    </Button>
                                    <Button
                                      variant="ghost"
                                      size="sm"
                                      className="h-7 text-xs text-green-600 hover:text-green-700 hover:bg-green-50"
                                      disabled={isMutating}
                                      onClick={() => pagarMutation.mutate(liq.id)}
                                    >
                                      <Banknote className="h-3.5 w-3.5 mr-1" />
                                      Generar Pagos
                                    </Button>
                                    <Button
                                      variant="ghost"
                                      size="sm"
                                      className="h-7 text-xs text-orange-600 hover:text-orange-700 hover:bg-orange-50"
                                      disabled={isMutating}
                                      onClick={() => anularMutation.mutate(liq.id)}
                                    >
                                      <XCircle className="h-3.5 w-3.5 mr-1" />
                                      Anular
                                    </Button>
                                  </>
                                )}

                                {liq.estado === 'en_pago' && (
                                  <>
                                    <Button
                                      variant="ghost"
                                      size="sm"
                                      className="h-7 text-xs text-cyan-600 hover:text-cyan-700 hover:bg-cyan-50"
                                      onClick={() => navigate(`/dashboard/nomina/prestaciones/${liq.id}/pagos`)}
                                    >
                                      <Banknote className="h-3.5 w-3.5 mr-1" />
                                      Ver Pagos
                                    </Button>
                                    <Button
                                      variant="ghost"
                                      size="sm"
                                      className="h-7 text-xs text-purple-600 hover:text-purple-700 hover:bg-purple-50"
                                      onClick={() => {
                                        setComprobanteEgresoLiqId(liq.id)
                                        setShowComprobanteEgreso(true)
                                      }}
                                      title="Vista previa del comprobante de egreso"
                                    >
                                      <FileText className="h-3.5 w-3.5 mr-1" />
                                      Comprobante
                                    </Button>
                                    <Button
                                      variant="ghost"
                                      size="sm"
                                      className="h-7 text-xs text-orange-600 hover:text-orange-700 hover:bg-orange-50"
                                      disabled={isMutating}
                                      onClick={() => anularMutation.mutate(liq.id)}
                                    >
                                      <XCircle className="h-3.5 w-3.5 mr-1" />
                                      Anular
                                    </Button>
                                  </>
                                )}

                                {liq.estado === 'pagada' && (
                                  <Button
                                    variant="ghost"
                                    size="sm"
                                    className="h-7 text-xs text-purple-600 hover:text-purple-700 hover:bg-purple-50"
                                    onClick={() => {
                                      setComprobanteEgresoLiqId(liq.id)
                                      setShowComprobanteEgreso(true)
                                    }}
                                    title="Ver comprobante de egreso"
                                  >
                                    <FileText className="h-3.5 w-3.5 mr-1" />
                                    Comprobante
                                  </Button>
                                )}
                              </div>
                            </TableCell>
                          </TableRow>
                        )
                      })}
                    </TableBody>
                  </Table>
                </div>
              )}
            </CardContent>
          </Card>

          {/* Dialog detalle individual */}
          <Dialog open={detalleId !== null} onOpenChange={(open) => !open && setDetalleId(null)}>
            <DialogContent className="max-w-lg">
              <DialogHeader>
                <DialogTitle>Detalle de Liquidación</DialogTitle>
              </DialogHeader>
              {detalleLiq ? (
                <div className="space-y-4 text-sm">
                  <div className="grid grid-cols-2 gap-x-4 gap-y-2">
                    <div className="text-gray-500">Empleado</div>
                    <div className="font-medium">{detalleLiq.empleado_nombre}</div>
                    <div className="text-gray-500">Documento</div>
                    <div>{detalleLiq.empleado_documento ?? '—'}</div>
                    <div className="text-gray-500">Tipo</div>
                    <div>{detalleLiq.tipo_nombre ?? detalleLiq.tipo}</div>
                    <div className="text-gray-500">Estado</div>
                    <div>
                      <Badge variant="outline" className={`text-xs ${BADGE_ESTADO[detalleLiq.estado] ?? ''}`}>
                        {LABEL_ESTADO[detalleLiq.estado] ?? detalleLiq.estado}
                      </Badge>
                    </div>
                    <div className="text-gray-500">Período</div>
                    <div>{formatFecha(detalleLiq.fecha_inicio)} — {formatFecha(detalleLiq.fecha_fin)}</div>
                    <div className="text-gray-500">Fecha liquidación</div>
                    <div>{formatFecha(detalleLiq.fecha_liquidacion)}</div>
                    {detalleLiq.motivo_retiro && (
                      <>
                        <div className="text-gray-500">Motivo retiro</div>
                        <div>{detalleLiq.motivo_retiro}</div>
                      </>
                    )}
                  </div>

                  <hr />

                  <div className="space-y-1">
                    <h4 className="font-semibold text-gray-700 mb-2">Prestaciones</h4>
                    {[
                      { label: 'Prima de vacaciones', valor: detalleLiq.prima_vacaciones },
                      { label: 'Bonificación por servicios', valor: detalleLiq.bonificacion_servicios },
                      { label: 'Bonificación de recreación', valor: detalleLiq.bonificacion_recreacion },
                      { label: 'Vacaciones', valor: detalleLiq.vacaciones },
                      { label: 'Prima de servicios', valor: detalleLiq.prima_servicios },
                      { label: 'Prima de navidad', valor: detalleLiq.prima_navidad },
                      { label: 'Cesantías', valor: detalleLiq.cesantias },
                      { label: 'Intereses de cesantías', valor: detalleLiq.intereses_cesantias },
                    ]
                      .filter((p) => p.valor > 0)
                      .map((p) => (
                        <div key={p.label} className="flex justify-between">
                          <span className="text-gray-600">{p.label}</span>
                          <span className="tabular-nums">{formatMoneda(p.valor)}</span>
                        </div>
                      ))}
                  </div>

                  <hr />

                  <div className="space-y-1">
                    <div className="flex justify-between font-medium">
                      <span>Total bruto</span>
                      <span className="tabular-nums">{formatMoneda(detalleLiq.total_bruto)}</span>
                    </div>
                    <div className="flex justify-between text-red-600">
                      <span>Deducciones</span>
                      <span className="tabular-nums">-{formatMoneda(detalleLiq.deducciones)}</span>
                    </div>
                    <div className="flex justify-between font-bold text-base pt-1 border-t">
                      <span>Total neto a pagar</span>
                      <span className="tabular-nums">{formatMoneda(detalleLiq.total_neto)}</span>
                    </div>
                  </div>

                  {detalleLiq.observaciones && (
                    <>
                      <hr />
                      <div>
                        <span className="text-gray-500 text-xs">Observaciones:</span>
                        <p className="text-sm mt-0.5 whitespace-pre-line">{detalleLiq.observaciones}</p>
                      </div>
                    </>
                  )}
                </div>
              ) : (
                <div className="flex justify-center py-8">
                  <RefreshCw className="h-5 w-5 animate-spin text-gray-400" />
                </div>
              )}
            </DialogContent>
          </Dialog>

          {/* Modal Comprobante de Egreso Individual */}
          {showComprobanteEgreso && comprobanteActual && (
            <ComprobanteEgresoUniversal
              data={comprobanteActual}
              inmutable={ceData?.inmutable}
              onCerrar={() => {
                setShowComprobanteEgreso(false)
                setComprobanteEgresoLiqId(null)
              }}
            />
          )}
        </TabsContent>

        {/* ═══════════════════════════════════════════════════
            TAB: COLECTIVAS
        ════════════════════════════════════════════════════ */}
        <TabsContent value="colectivas" className="space-y-6 mt-4">

          <div className="flex items-center justify-between">
            <p className="text-sm text-gray-500">
              Pagos masivos a todos los empleados activos — prima de servicios, prima de navidad, cesantías
            </p>
            <div className="flex items-center gap-2">
              <Button variant="outline" size="sm" onClick={() => refetchColectivos()} disabled={loadingColectivos}>
                <RefreshCw className={`h-4 w-4 mr-1 ${loadingColectivos ? 'animate-spin' : ''}`} />
                Actualizar
              </Button>
              <Button
                onClick={() => {
                  // Pre-rellenar con prima_servicios por defecto
                  const inicial = { ...FORM_COLECTIVO_INICIAL }
                  const fechas = fechasPorTipo('prima_servicios', vigenciaAnio)
                  if (fechas) { inicial.fecha_inicio = fechas.fecha_inicio; inicial.fecha_fin = fechas.fecha_fin }
                  setFormColectivo(inicial)
                  setShowCrearColectivo(true)
                }}
                className="bg-gesprecon-primary-600 hover:bg-gesprecon-primary-700 text-white"
              >
                <Plus className="h-4 w-4 mr-2" />
                Crear Pago Colectivo
              </Button>
            </div>
          </div>

          {/* Banner informativo */}
          <div className="rounded-md border border-blue-200 bg-blue-50 px-4 py-3 flex gap-3">
            <Users className="h-5 w-5 text-blue-600 shrink-0 mt-0.5" />
            <div className="text-sm text-blue-700 space-y-1">
              <p className="font-medium">Prestaciones Sociales Colectivas</p>
              <p>
                Al calcular un período colectivo, el sistema liquida automáticamente la prestación
                para cada empleado activo vinculado. Una vez aprobado, el período aparece en el
                <strong> listado de períodos de nómina</strong>, donde podrá confirmar el pago,
                generar comprobantes de egreso y cerrar el período.
              </p>
            </div>
          </div>

          {/* Lista de periodos colectivos */}
          <Card>
            <CardHeader className="pb-3">
              <CardTitle className="text-base">Períodos Colectivos — Vigencia {vigenciaAnio}</CardTitle>
            </CardHeader>
            <CardContent>
              {loadingColectivos ? (
                <div className="flex justify-center py-12">
                  <RefreshCw className="h-6 w-6 animate-spin text-gray-400" />
                </div>
              ) : !periodosColectivos?.results?.length ? (
                <div className="text-center py-12 text-gray-400">
                  <FileText className="h-10 w-10 mx-auto mb-3 opacity-40" />
                  <p className="text-sm font-medium">No hay períodos colectivos en {vigenciaAnio}</p>
                  <p className="text-xs mt-1">Cree el primero con el botón "Crear Pago Colectivo"</p>
                </div>
              ) : (
                <div className="overflow-x-auto">
                  <Table>
                    <TableHeader>
                      <TableRow>
                        <TableHead>Tipo</TableHead>
                        <TableHead>Período de Causación</TableHead>
                        <TableHead className="text-right">Empleados</TableHead>
                        <TableHead className="text-right">Neto Total</TableHead>
                        <TableHead>Estado</TableHead>
                        <TableHead className="w-[200px]">Acciones</TableHead>
                      </TableRow>
                    </TableHeader>
                    <TableBody>
                      {periodosColectivos.results.map((p: PeriodoNomina) => (
                        <TableRow key={p.id}>
                          <TableCell>
                            <div className="font-medium text-sm">
                              {LABEL_TIPO_COLECTIVO[p.tipo_periodo as string] ?? p.tipo_periodo}
                            </div>
                            <div className="text-xs text-gray-400">{p.codigo}</div>
                          </TableCell>

                          <TableCell className="text-xs text-gray-600 whitespace-nowrap">
                            {formatFecha(p.fecha_inicio)}
                            <br />
                            al {formatFecha(p.fecha_fin)}
                          </TableCell>

                          <TableCell className="text-right font-semibold text-sm">
                            {p.total_empleados ?? '—'}
                          </TableCell>

                          <TableCell className="text-right font-semibold text-sm tabular-nums">
                            {p.total_neto_pagar != null ? formatMoneda(p.total_neto_pagar) : '—'}
                          </TableCell>

                          <TableCell>
                            <Badge
                              variant="outline"
                              className={`text-xs ${BADGE_PERIODO_ESTADO[p.estado] ?? ''}`}
                            >
                              {LABEL_PERIODO_ESTADO[p.estado] ?? p.estado}
                            </Badge>
                          </TableCell>

                          <TableCell>
                            <div className="flex items-center gap-1">
                              <Button
                                variant="ghost"
                                size="sm"
                                className="h-7 w-7 p-0 text-gray-500 hover:text-gray-700"
                                onClick={() => navigate(`/dashboard/nomina/liquidacion/${p.id}`)}
                                title="Ver detalle"
                              >
                                <Eye className="h-3.5 w-3.5" />
                              </Button>

                              {p.estado === 'borrador' && (
                                <Button
                                  variant="ghost"
                                  size="sm"
                                  className="h-7 text-xs text-blue-600 hover:text-blue-700 hover:bg-blue-50"
                                  disabled={isMutatingColectivo}
                                  onClick={() => calcularColectivo.mutate({ id: p.id })}
                                >
                                  <Calculator className="h-3.5 w-3.5 mr-1" />
                                  Calcular
                                </Button>
                              )}

                              {p.estado === 'calculado' && (
                                <>
                                  <Button
                                    variant="ghost"
                                    size="sm"
                                    className="h-7 text-xs text-orange-600 hover:text-orange-700 hover:bg-orange-50"
                                    disabled={isMutatingColectivo}
                                    onClick={() => calcularColectivo.mutate({ id: p.id, recalcular: true })}
                                    title="Recalcula con los parámetros actuales (aplica redondeos y ajustes)"
                                  >
                                    <Calculator className="h-3.5 w-3.5 mr-1" />
                                    Recalcular
                                  </Button>
                                  <Button
                                    variant="ghost"
                                    size="sm"
                                    className="h-7 text-xs text-green-600 hover:text-green-700 hover:bg-green-50"
                                    disabled={isMutatingColectivo}
                                    onClick={() => aprobarColectivo.mutate(p.id)}
                                  >
                                    <CheckCircle className="h-3.5 w-3.5 mr-1" />
                                    Aprobar
                                  </Button>
                                </>
                              )}


                            </div>
                          </TableCell>
                        </TableRow>
                      ))}
                    </TableBody>
                  </Table>
                </div>
              )}
            </CardContent>
          </Card>

          {/* Dialog: Crear Período Colectivo */}
          <Dialog open={showCrearColectivo} onOpenChange={setShowCrearColectivo}>
            <DialogContent className="max-w-lg">
              <DialogHeader>
                <DialogTitle>Crear Pago Colectivo de Prestaciones</DialogTitle>
              </DialogHeader>

              <div className="grid gap-4 py-2">
                {/* Tipo */}
                <div className="grid gap-1.5">
                  <Label>Tipo de Prestación</Label>
                  <Select
                    value={formColectivo.tipo_periodo}
                    onValueChange={handleTipoColectivoChange}
                  >
                    <SelectTrigger><SelectValue /></SelectTrigger>
                    <SelectContent>
                      {Array.from(TIPOS_PRESTACIONES_COLECTIVAS).map((tipo) => (
                        <SelectItem key={tipo} value={tipo}>
                          {LABEL_TIPO_COLECTIVO[tipo] ?? tipo}
                        </SelectItem>
                      ))}
                    </SelectContent>
                  </Select>
                  {DESCRIPCION_TIPO_COLECTIVO[formColectivo.tipo_periodo] && (
                    <p className="text-xs text-muted-foreground flex gap-1">
                      <Info className="h-3 w-3 shrink-0 mt-0.5" />
                      {DESCRIPCION_TIPO_COLECTIVO[formColectivo.tipo_periodo]}
                    </p>
                  )}
                </div>

                {/* Año y mes */}
                <div className="grid grid-cols-2 gap-4">
                  <div className="grid gap-1.5">
                    <Label>Año</Label>
                    <Input
                      type="number"
                      value={vigenciaAnio}
                      readOnly
                      className="bg-muted cursor-not-allowed opacity-70"
                      title="El año está fijado por la vigencia fiscal"
                    />
                  </div>
                  <div className="grid gap-1.5">
                    <Label>Mes de Pago</Label>
                    {mesBloqueado ? (
                      <Input
                        type="text"
                        value={['Enero','Febrero','Marzo','Abril','Mayo','Junio',
                                'Julio','Agosto','Septiembre','Octubre','Noviembre','Diciembre'][formColectivo.mes - 1]}
                        readOnly
                        className="bg-muted cursor-not-allowed opacity-70"
                        title="El mes de pago está determinado por la normativa"
                      />
                    ) : (
                      <Select
                        value={String(formColectivo.mes)}
                        onValueChange={(v) => setFormColectivo((f) => ({ ...f, mes: Number(v) }))}
                      >
                        <SelectTrigger><SelectValue /></SelectTrigger>
                        <SelectContent>
                          {['Enero','Febrero','Marzo','Abril','Mayo','Junio',
                            'Julio','Agosto','Septiembre','Octubre','Noviembre','Diciembre'
                          ].map((m, i) => (
                            <SelectItem key={i + 1} value={String(i + 1)}>{m}</SelectItem>
                          ))}
                        </SelectContent>
                      </Select>
                    )}
                  </div>
                </div>

                {/* Fechas de causación */}
                <div className="grid grid-cols-2 gap-4">
                  <div className="grid gap-1.5">
                    <Label>Inicio del Período de Causación</Label>
                    <Input
                      type="date"
                      value={formColectivo.fecha_inicio}
                      onChange={(e) => setFormColectivo((f) => ({ ...f, fecha_inicio: e.target.value }))}
                    />
                  </div>
                  <div className="grid gap-1.5">
                    <Label>Corte del Período de Causación</Label>
                    <Input
                      type="date"
                      value={formColectivo.fecha_fin}
                      onChange={(e) => setFormColectivo((f) => ({ ...f, fecha_fin: e.target.value }))}
                    />
                  </div>
                </div>

                {(formColectivo.fecha_inicio || formColectivo.fecha_fin) && (
                  <p className="text-xs text-muted-foreground -mt-2 flex gap-1">
                    <Info className="h-3 w-3 shrink-0 mt-0.5" />
                    Fechas pre-llenadas según normativa. Puede ajustarlas si el período es proporcional.
                  </p>
                )}

                {/* Fecha de pago (opcional) */}
                <div className="grid gap-1.5">
                  <Label>
                    Fecha de Pago <span className="text-muted-foreground text-xs">(opcional)</span>
                  </Label>
                  <Input
                    type="date"
                    value={formColectivo.fecha_pago}
                    onChange={(e) => setFormColectivo((f) => ({ ...f, fecha_pago: e.target.value }))}
                  />
                </div>
              </div>

              <DialogFooter>
                <Button variant="outline" onClick={() => setShowCrearColectivo(false)}>
                  Cancelar
                </Button>
                <Button
                  disabled={crearColectivo.isPending || !formColectivo.fecha_inicio || !formColectivo.fecha_fin}
                  onClick={handleCrearColectivo}
                  className="bg-gesprecon-primary-600 hover:bg-gesprecon-primary-700 text-white"
                >
                  {crearColectivo.isPending ? 'Creando...' : 'Crear Período'}
                </Button>
              </DialogFooter>
            </DialogContent>
          </Dialog>

        </TabsContent>
      </Tabs>
    </div>
  )
}

export default PrestacionesPage
