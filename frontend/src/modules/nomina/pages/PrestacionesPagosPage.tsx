/**
 * PrestacionesPagosPage — Confirmación de pagos individuales de una liquidación EN_PAGO.
 *
 * Muestra cada prestación como un concepto pendiente (OPDetalleRubro).
 * El tesorero selecciona los que va a pagar hoy, ingresa fecha, medio y comprobante
 * y confirma. En ese momento se crea el PP con número consecutivo real.
 *
 * Puede volver en otro día para confirmar los conceptos restantes.
 *
 * Flujo: LiquidaciónEN_PAGO → seleccionar conceptos → confirmar-pago → PPs creados → PAGADA (todos)
 * Decreto 1045/1978 — Régimen de prestaciones sociales del sector público colombiano
 */

import React, { useState, useMemo } from 'react'
import { useParams, useNavigate } from 'react-router-dom'
import { toast } from 'sonner'
import {
  ArrowLeft,
  CheckCircle2,
  Clock,
  XCircle,
  Banknote,
  CreditCard,
  FileText,
  User,
  Calendar,
  ChevronRight,
  AlertCircle,
  RefreshCw,
  Receipt,
  ScrollText,
} from 'lucide-react'

import { Button } from '@/components/ui/button'
import { Badge } from '@/components/ui/badge'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'
import { Checkbox } from '@/components/ui/checkbox'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'
import { Textarea } from '@/components/ui/textarea'
import { Separator } from '@/components/ui/separator'
import { Alert, AlertDescription } from '@/components/ui/alert'
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from '@/components/ui/select'
import {
  Dialog,
  DialogContent,
  DialogHeader,
  DialogTitle,
  DialogFooter,
  DialogDescription,
} from '@/components/ui/dialog'

import {
  useDetalleLiquidacion,
  useEstadoPagosLiquidacion,
  useConfirmarPagoLiquidacion,
} from '../hooks/usePrestaciones'
import { liquidacionPrestacionesService } from '../services/prestacionesService'
import { formatISODate, getTodayISO } from '@/utils/dateUtils'

// ── Helpers ───────────────────────────────────────────────────────────────────

const COP = new Intl.NumberFormat('es-CO', {
  style: 'currency',
  currency: 'COP',
  maximumFractionDigits: 2,
})

const formatMoneda = (v: string | number) => COP.format(Number(v))

const formatFecha = (f?: string | null) =>
  f
    ? formatISODate(f, {
        day: '2-digit',
        month: 'short',
        year: 'numeric',
      })
    : '—'

const hoy = () => getTodayISO()

// ── Tipos locales ─────────────────────────────────────────────────────────────

interface PagoInfo {
  detalle_op_id: number
  concepto: string
  valor: string
  estado: 'PENDIENTE' | 'PAGADO' | 'ANULADO'
  pp_id: number | null
  numero_pp: string | null
  fecha_pago: string | null
  numero_comprobante: string | null
}

interface FormConfirmacion {
  fecha_pago: string
  medio_pago: 'TRANSFERENCIA' | 'CHEQUE' | 'EFECTIVO'
  numero_comprobante: string
  observaciones: string
}

interface FormResolucion {
  numero_resolucion: string
  fecha_resolucion: string
  formato: 'pdf' | 'html'
}

// ── Constantes de colores (light + dark) ─────────────────────────────────────

// Badges de estado — combinan light y dark en una sola cadena de clases
const BADGE_ESTADO: Record<string, { color: string; icon: React.ReactNode; label: string }> = {
  PENDIENTE: {
    color: [
      'bg-amber-50 text-amber-700 border-amber-200',
      'dark:bg-amber-900/30 dark:text-amber-300 dark:border-amber-600/40',
    ].join(' '),
    icon: <Clock className="h-3 w-3" />,
    label: 'Pendiente',
  },
  PAGADO: {
    color: [
      'bg-emerald-50 text-emerald-700 border-emerald-200',
      'dark:bg-emerald-900/30 dark:text-emerald-300 dark:border-emerald-600/40',
    ].join(' '),
    icon: <CheckCircle2 className="h-3 w-3" />,
    label: 'Pagado',
  },
  ANULADO: {
    color: [
      'bg-red-50 text-red-700 border-red-200',
      'dark:bg-red-900/30 dark:text-red-300 dark:border-red-600/40',
    ].join(' '),
    icon: <XCircle className="h-3 w-3" />,
    label: 'Anulado',
  },
}

// Clases reutilizables para tarjetas de resumen
const CARD_NEUTRAL = 'border-gray-200 dark:border-gray-700 bg-white dark:bg-gray-800/60'
const CARD_PAGADO  = 'border-emerald-200 dark:border-emerald-700/50 bg-emerald-50/50 dark:bg-emerald-900/20'
const CARD_PENDIENTE = 'border-amber-200 dark:border-amber-700/50 bg-amber-50/50 dark:bg-amber-900/20'

// Clases de texto reutilizables
const TEXT_LABEL_NEUTRAL  = 'text-gray-500 dark:text-gray-400 uppercase tracking-wide'
const TEXT_VALUE_NEUTRAL  = 'text-gray-900 dark:text-gray-100'
const TEXT_HINT_NEUTRAL   = 'text-gray-400 dark:text-gray-500'
const TEXT_LABEL_PAGADO   = 'text-emerald-600 dark:text-emerald-400 uppercase tracking-wide'
const TEXT_VALUE_PAGADO   = 'text-emerald-700 dark:text-emerald-300'
const TEXT_HINT_PAGADO    = 'text-emerald-500 dark:text-emerald-500'
const TEXT_LABEL_PENDIENTE = 'text-amber-600 dark:text-amber-400 uppercase tracking-wide'
const TEXT_VALUE_PENDIENTE = 'text-amber-700 dark:text-amber-300'
const TEXT_HINT_PENDIENTE  = 'text-amber-500 dark:text-amber-500'

const MEDIOS_PAGO = [
  { value: 'TRANSFERENCIA', label: 'Transferencia Bancaria' },
  { value: 'CHEQUE', label: 'Cheque' },
  { value: 'EFECTIVO', label: 'Efectivo' },
] as const

// ── Componente Principal ──────────────────────────────────────────────────────

const PrestacionesPagosPage: React.FC = () => {
  const { id } = useParams<{ id: string }>()
  const navigate = useNavigate()
  const liquidacionId = id ? parseInt(id, 10) : null

  // Queries
  const { data: liquidacion, isLoading: loadingLiq } = useDetalleLiquidacion(liquidacionId)
  const {
    data: estadoPagos,
    isLoading: loadingPagos,
    refetch: refetchPagos,
  } = useEstadoPagosLiquidacion(liquidacionId)

  const confirmarMutation = useConfirmarPagoLiquidacion()

  // Estado local
  const [seleccionados, setSeleccionados] = useState<Set<number>>(new Set())
  const [dialogAbierto, setDialogAbierto] = useState(false)
  const [dialogResolucion, setDialogResolucion] = useState(false)
  const [formResolucion, setFormResolucion] = useState<FormResolucion>({
    numero_resolucion: '',
    fecha_resolucion: hoy(),
    formato: 'pdf',
  })

  const [form, setForm] = useState<FormConfirmacion>({
    fecha_pago: hoy(),
    medio_pago: 'TRANSFERENCIA',
    numero_comprobante: '',
    observaciones: '',
  })

  // ── Derivados ──
  const pagos = useMemo<PagoInfo[]>(
    () => (estadoPagos?.conceptos ?? []) as PagoInfo[],
    [estadoPagos],
  )

  const pagosPendientes = useMemo(
    () => pagos.filter((p) => p.estado === 'PENDIENTE'),
    [pagos],
  )
  const pagosElaborados = pagosPendientes

  const totalPagado = Number(estadoPagos?.total_pagado ?? 0)
  const totalPendiente = Number(estadoPagos?.total_pendiente ?? 0)
  const totalPrestaciones = Number(estadoPagos?.total_prestaciones ?? 0)
  const progreso =
    totalPrestaciones > 0 ? Math.round((totalPagado / totalPrestaciones) * 100) : 0

  const todosPagados = pagos.length > 0 && pagosElaborados.length === 0

  const seleccionadosArray = Array.from(seleccionados)

  // ── Handlers de selección ──

  const toggleSeleccion = (detalleOpId: number) => {
    setSeleccionados((prev) => {
      const next = new Set(prev)
      if (next.has(detalleOpId)) next.delete(detalleOpId)
      else next.add(detalleOpId)
      return next
    })
  }

  const seleccionarTodosPendientes = () => {
    setSeleccionados(new Set(pagosPendientes.map((p) => p.detalle_op_id)))
  }

  const limpiarSeleccion = () => setSeleccionados(new Set())

  // ── Confirmación ──

  const abrirDialogo = () => {
    if (seleccionados.size === 0) {
      toast.warning('Selecciona al menos un pago para confirmar.')
      return
    }
    setDialogAbierto(true)
  }

  const handleConfirmar = () => {
    if (!liquidacionId) return
    if (!form.fecha_pago) {
      toast.error('Ingresa la fecha de pago.')
      return
    }

    confirmarMutation.mutate(
      {
        id: liquidacionId,
        data: {
          detalle_op_ids: seleccionadosArray,
          fecha_pago: form.fecha_pago,
          medio_pago: form.medio_pago,
          numero_comprobante: form.numero_comprobante || undefined,
          observaciones: form.observaciones || undefined,
        },
      },
      {
        onSuccess: (res) => {
          setDialogAbierto(false)
          limpiarSeleccion()
          refetchPagos()

          const confirmados = res.confirmados.length
          if (res.errores.length > 0) {
            toast.warning(
              `${confirmados} pago(s) confirmado(s). Errores: ${res.errores.join(', ')}`,
            )
          } else if (res.todos_pagados) {
            toast.success(
              `¡Todos los pagos confirmados! La liquidación pasó a estado PAGADA.`,
            )
            setTimeout(() => navigate('/dashboard/nomina/prestaciones'), 1500)
          } else {
            toast.success(
              `${confirmados} pago(s) confirmado(s) el ${formatFecha(res.fecha_pago)}.`,
            )
          }
        },
        onError: (err) => {
          toast.error((err as Error).message ?? 'Error al confirmar los pagos.')
        },
      },
    )
  }

  // ── Render ────────────────────────────────────────────────────────────────

  const isLoading = loadingLiq || loadingPagos

  return (
    <div className="space-y-6 p-6 max-w-4xl mx-auto">

      {/* Encabezado */}
      <div className="flex items-start gap-3">
        <Button
          variant="ghost"
          size="sm"
          className="mt-0.5 text-gray-500 hover:text-gray-700 dark:text-gray-400 dark:hover:text-gray-200"
          onClick={() => navigate('/dashboard/nomina/prestaciones')}
        >
          <ArrowLeft className="h-4 w-4 mr-1" />
          Volver
        </Button>

        <div className="flex-1 min-w-0">
          <div className="flex items-center gap-2 flex-wrap">
            <h1 className="text-xl font-semibold text-gray-900 dark:text-gray-100">
              Pagos Individuales — Prestaciones Sociales
            </h1>
            {estadoPagos && (
              <Badge
                variant="outline"
                className={
                  todosPagados
                    ? 'bg-emerald-50 text-emerald-700 border-emerald-200 dark:bg-emerald-900/30 dark:text-emerald-300 dark:border-emerald-600/40'
                    : 'bg-cyan-50 text-cyan-700 border-cyan-200 dark:bg-cyan-900/30 dark:text-cyan-300 dark:border-cyan-600/40'
                }
              >
                {todosPagados ? 'Pagada' : 'En Pago'}
              </Badge>
            )}
          </div>

          {liquidacion && (
            <div className="flex items-center gap-4 mt-1 text-sm text-gray-500 dark:text-gray-400 flex-wrap">
              <span className="flex items-center gap-1">
                <User className="h-3.5 w-3.5" />
                {liquidacion.empleado_nombre}
                {liquidacion.empleado_documento && (
                  <span className="text-gray-400 dark:text-gray-500">
                    ({liquidacion.empleado_documento})
                  </span>
                )}
              </span>
              <ChevronRight className="h-3.5 w-3.5 text-gray-300 dark:text-gray-600" />
              <span className="flex items-center gap-1">
                <Calendar className="h-3.5 w-3.5" />
                {formatFecha(liquidacion.fecha_inicio)} — {formatFecha(liquidacion.fecha_fin)}
              </span>
            </div>
          )}
        </div>

        {liquidacionId && pagos.some((p) => p.estado === 'PAGADO') && (
          <Button
            variant="outline"
            size="sm"
            className="text-emerald-600 hover:text-emerald-800 border-emerald-200 hover:border-emerald-400 dark:text-emerald-400 dark:hover:text-emerald-300 dark:border-emerald-700/50 gap-1.5"
            onClick={() => {
              if (!liquidacionId) return
              liquidacionPrestacionesService.generarComprobantePago(liquidacionId)
            }}
            title="Comprobante de Pago"
          >
            <Receipt className="h-4 w-4" />
            <span className="hidden sm:inline">Comprobante</span>
          </Button>
        )}

        {liquidacionId && liquidacion?.desglose_calculo && (
          <Button
            variant="outline"
            size="sm"
            className="text-gray-600 hover:text-gray-800 dark:text-gray-300 dark:hover:text-gray-100 gap-1.5"
            onClick={() => setDialogResolucion(true)}
            title="Generar Resolución"
          >
            <ScrollText className="h-4 w-4" />
            <span className="hidden sm:inline">Resolución</span>
          </Button>
        )}

        <Button
          variant="ghost"
          size="sm"
          className="text-gray-400 hover:text-gray-600 dark:text-gray-500 dark:hover:text-gray-300"
          onClick={() => refetchPagos()}
          title="Actualizar"
        >
          <RefreshCw className="h-4 w-4" />
        </Button>
      </div>

      {/* Alerta si ya está completamente pagada */}
      {todosPagados && (
        <Alert className="border-emerald-200 bg-emerald-50 dark:border-emerald-700/50 dark:bg-emerald-900/20">
          <CheckCircle2 className="h-4 w-4 text-emerald-600 dark:text-emerald-400" />
          <AlertDescription className="text-emerald-700 dark:text-emerald-300">
            Todos los pagos han sido confirmados. La liquidación está <strong>PAGADA</strong>.
          </AlertDescription>
        </Alert>
      )}

      {isLoading ? (
        <div className="flex items-center justify-center py-20 text-gray-400 dark:text-gray-500">
          <RefreshCw className="h-5 w-5 animate-spin mr-2" />
          Cargando pagos...
        </div>
      ) : (
        <>
          {/* Tarjetas de resumen */}
          <div className="grid grid-cols-3 gap-4">
            <Card className={CARD_NEUTRAL}>
              <CardContent className="pt-4 pb-4">
                <p className={`text-xs ${TEXT_LABEL_NEUTRAL} mb-1`}>Total Liquidación</p>
                <p className={`text-lg font-semibold ${TEXT_VALUE_NEUTRAL}`}>
                  {formatMoneda(totalPrestaciones)}
                </p>
                <p className={`text-xs ${TEXT_HINT_NEUTRAL} mt-0.5`}>
                  {pagos.length} concepto(s)
                </p>
              </CardContent>
            </Card>

            <Card className={CARD_PAGADO}>
              <CardContent className="pt-4 pb-4">
                <p className={`text-xs ${TEXT_LABEL_PAGADO} mb-1`}>Pagado</p>
                <p className={`text-lg font-semibold ${TEXT_VALUE_PAGADO}`}>
                  {formatMoneda(totalPagado)}
                </p>
                <p className={`text-xs ${TEXT_HINT_PAGADO} mt-0.5`}>
                  {pagos.filter((p) => p.estado === 'PAGADO').length} de {pagos.length} conceptos
                </p>
              </CardContent>
            </Card>

            <Card className={CARD_PENDIENTE}>
              <CardContent className="pt-4 pb-4">
                <p className={`text-xs ${TEXT_LABEL_PENDIENTE} mb-1`}>Pendiente</p>
                <p className={`text-lg font-semibold ${TEXT_VALUE_PENDIENTE}`}>
                  {formatMoneda(totalPendiente)}
                </p>
                <p className={`text-xs ${TEXT_HINT_PENDIENTE} mt-0.5`}>
                  {pagosElaborados.length} por confirmar
                </p>
              </CardContent>
            </Card>
          </div>

          {/* Barra de progreso */}
          {pagos.length > 0 && (
            <div className="space-y-1.5">
              <div className="flex justify-between text-xs text-gray-500 dark:text-gray-400">
                <span>Progreso de pagos</span>
                <span>{progreso}%</span>
              </div>
              <div className="h-2 bg-gray-100 dark:bg-gray-700 rounded-full overflow-hidden">
                <div
                  className={`h-full bg-emerald-500 dark:bg-emerald-400 rounded-full transition-all duration-500 w-[${progreso}%]`}
                />
              </div>
            </div>
          )}

          {/* Cabecera de acciones */}
          {pagosElaborados.length > 0 && (
            <div className="flex items-center justify-between">
              <div className="flex items-center gap-3">
                <span className="text-sm text-gray-600 dark:text-gray-300">
                  {seleccionados.size > 0
                    ? `${seleccionados.size} seleccionado(s)`
                    : 'Selecciona los pagos a confirmar'}
                </span>
                {seleccionados.size > 0 && (
                  <button
                    onClick={limpiarSeleccion}
                    className="text-xs text-gray-400 hover:text-gray-600 dark:text-gray-500 dark:hover:text-gray-300 underline"
                  >
                    Limpiar
                  </button>
                )}
                {seleccionados.size < pagosElaborados.length && (
                  <button
                    onClick={seleccionarTodosPendientes}
                    className="text-xs text-blue-500 hover:text-blue-700 dark:text-blue-400 dark:hover:text-blue-300 underline"
                  >
                    Seleccionar todos los pendientes
                  </button>
                )}
              </div>

              <Button
                size="sm"
                disabled={seleccionados.size === 0 || confirmarMutation.isPending}
                onClick={abrirDialogo}
                className="bg-emerald-600 hover:bg-emerald-700 dark:bg-emerald-600 dark:hover:bg-emerald-500 text-white"
              >
                <Receipt className="h-3.5 w-3.5 mr-1.5" />
                Confirmar pago{seleccionados.size > 1 ? 's' : ''}
                {seleccionados.size > 0 && (
                  <span className="ml-1.5 bg-emerald-500 dark:bg-emerald-700 rounded-full px-1.5 py-0.5 text-[10px] font-bold">
                    {seleccionados.size}
                  </span>
                )}
              </Button>
            </div>
          )}

          {/* Lista de conceptos */}
          <Card className="border-gray-200 dark:border-gray-700 bg-white dark:bg-gray-800/60">
            <CardHeader className="pb-3 pt-4 px-4">
              <CardTitle className="text-sm font-medium text-gray-700 dark:text-gray-300">
                Prestaciones — Estado de Pagos
              </CardTitle>
            </CardHeader>
            <CardContent className="p-0">
              {pagos.length === 0 ? (
                <div className="flex flex-col items-center justify-center py-12 text-gray-400 dark:text-gray-500">
                  <FileText className="h-8 w-8 mb-2 opacity-40" />
                  <p className="text-sm">No hay conceptos registrados para esta liquidación.</p>
                </div>
              ) : (
                <div className="divide-y divide-gray-100 dark:divide-gray-700/60">
                  {pagos.map((pago) => {
                    const esPendiente = pago.estado === 'PENDIENTE'
                    const estaSeleccionado = seleccionados.has(pago.detalle_op_id)
                    const badge = BADGE_ESTADO[pago.estado] ?? BADGE_ESTADO.PENDIENTE

                    return (
                      <div
                        key={pago.detalle_op_id}
                        className={[
                          'flex items-center gap-4 px-4 py-3.5 transition-colors',
                          esPendiente
                            ? 'hover:bg-gray-50 dark:hover:bg-gray-700/40 cursor-pointer'
                            : 'opacity-80',
                          estaSeleccionado
                            ? 'bg-blue-50/60 dark:bg-blue-900/20'
                            : '',
                        ]
                          .filter(Boolean)
                          .join(' ')}
                        onClick={() => esPendiente && toggleSeleccion(pago.detalle_op_id)}
                      >
                        {/* Checkbox */}
                        <div onClick={(e) => e.stopPropagation()}>
                          <Checkbox
                            checked={estaSeleccionado}
                            disabled={!esPendiente}
                            onCheckedChange={() =>
                              esPendiente && toggleSeleccion(pago.detalle_op_id)
                            }
                            className={esPendiente ? 'cursor-pointer' : 'opacity-40'}
                          />
                        </div>

                        {/* Ícono de estado */}
                        <div
                          className={[
                            'flex-shrink-0 w-8 h-8 rounded-lg flex items-center justify-center',
                            pago.estado === 'PAGADO'
                              ? 'bg-emerald-100 dark:bg-emerald-900/40'
                              : pago.estado === 'ANULADO'
                                ? 'bg-red-100 dark:bg-red-900/40'
                                : 'bg-amber-100 dark:bg-amber-900/40',
                          ].join(' ')}
                        >
                          {pago.estado === 'PAGADO' ? (
                            <CheckCircle2 className="h-4 w-4 text-emerald-600 dark:text-emerald-400" />
                          ) : pago.estado === 'ANULADO' ? (
                            <XCircle className="h-4 w-4 text-red-500 dark:text-red-400" />
                          ) : (
                            <Banknote className="h-4 w-4 text-amber-600 dark:text-amber-400" />
                          )}
                        </div>

                        {/* Concepto */}
                        <div className="flex-1 min-w-0">
                          <p className="text-sm font-medium text-gray-800 dark:text-gray-200 truncate">
                            {pago.concepto}
                          </p>
                          <p className="text-xs text-gray-400 dark:text-gray-500 mt-0.5">
                            {pago.numero_pp ?? 'PP pendiente de confirmación'}
                          </p>
                        </div>

                        {/* Valor */}
                        <div className="text-right flex-shrink-0">
                          <p className="text-sm font-semibold text-gray-900 dark:text-gray-100">
                            {formatMoneda(pago.valor)}
                          </p>
                          {pago.estado === 'PAGADO' && pago.fecha_pago && (
                            <p className="text-xs text-gray-400 dark:text-gray-500 mt-0.5">
                              {formatFecha(pago.fecha_pago)}
                            </p>
                          )}
                        </div>

                        {/* Estado + comprobante */}
                        <div className="flex flex-col items-end gap-1 flex-shrink-0 min-w-[90px]">
                          <Badge
                            variant="outline"
                            className={`text-[10px] flex items-center gap-1 ${badge.color}`}
                          >
                            {badge.icon}
                            {badge.label}
                          </Badge>
                          {pago.numero_comprobante && (
                            <span className="text-[10px] text-gray-400 dark:text-gray-500 flex items-center gap-1">
                              <CreditCard className="h-2.5 w-2.5" />
                              {pago.numero_comprobante}
                            </span>
                          )}
                        </div>
                      </div>
                    )
                  })}
                </div>
              )}
            </CardContent>
          </Card>
        </>
      )}

      {/* ── Dialog de Resolución ── */}
      <Dialog open={dialogResolucion} onOpenChange={setDialogResolucion}>
        <DialogContent className="max-w-sm">
          <DialogHeader>
            <DialogTitle className="flex items-center gap-2 text-gray-900 dark:text-gray-100">
              <ScrollText className="h-4 w-4 text-blue-600 dark:text-blue-400" />
              Generar Resolución
            </DialogTitle>
            <DialogDescription className="text-gray-500 dark:text-gray-400">
              Acto administrativo de reconocimiento y pago de prestaciones sociales.
            </DialogDescription>
          </DialogHeader>

          <div className="space-y-4">
            <div className="space-y-1.5">
              <Label className="text-sm font-medium text-gray-700 dark:text-gray-300">
                N° Resolución{' '}
                <span className="font-normal text-gray-400 dark:text-gray-500">(opcional)</span>
              </Label>
              <Input
                placeholder="Ej: 025-2025"
                value={formResolucion.numero_resolucion}
                onChange={(e) =>
                  setFormResolucion((f) => ({ ...f, numero_resolucion: e.target.value }))
                }
                className="text-sm"
              />
            </div>

            <div className="space-y-1.5">
              <Label className="text-sm font-medium text-gray-700 dark:text-gray-300">
                Fecha de la resolución
              </Label>
              <Input
                type="date"
                value={formResolucion.fecha_resolucion}
                onChange={(e) =>
                  setFormResolucion((f) => ({ ...f, fecha_resolucion: e.target.value }))
                }
                className="text-sm"
              />
            </div>

            <div className="space-y-1.5">
              <Label className="text-sm font-medium text-gray-700 dark:text-gray-300">
                Formato
              </Label>
              <Select
                value={formResolucion.formato}
                onValueChange={(v) =>
                  setFormResolucion((f) => ({ ...f, formato: v as 'pdf' | 'html' }))
                }
              >
                <SelectTrigger className="text-sm">
                  <SelectValue />
                </SelectTrigger>
                <SelectContent>
                  <SelectItem value="pdf" className="text-sm">PDF (requiere WeasyPrint)</SelectItem>
                  <SelectItem value="html" className="text-sm">HTML (vista previa en navegador)</SelectItem>
                </SelectContent>
              </Select>
            </div>
          </div>

          <DialogFooter>
            <Button
              variant="outline"
              size="sm"
              onClick={() => setDialogResolucion(false)}
            >
              Cancelar
            </Button>
            <Button
              size="sm"
              className="bg-blue-600 hover:bg-blue-700 dark:bg-blue-600 dark:hover:bg-blue-500 text-white"
              onClick={() => {
                if (!liquidacionId) return
                liquidacionPrestacionesService.generarResolucion(liquidacionId, {
                  numeroResolucion: formResolucion.numero_resolucion || undefined,
                  fechaResolucion: formResolucion.fecha_resolucion || undefined,
                  formato: formResolucion.formato,
                })
                setDialogResolucion(false)
              }}
            >
              <ScrollText className="h-3.5 w-3.5 mr-1.5" />
              Generar
            </Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>

      {/* ── Dialog de confirmación ── */}
      <Dialog open={dialogAbierto} onOpenChange={setDialogAbierto}>
        <DialogContent className="max-w-md">
          <DialogHeader>
            <DialogTitle className="flex items-center gap-2 text-gray-900 dark:text-gray-100">
              <Receipt className="h-4 w-4 text-emerald-600 dark:text-emerald-400" />
              Confirmar Pago
            </DialogTitle>
            <DialogDescription className="text-gray-500 dark:text-gray-400">
              {seleccionados.size === 1
                ? 'Registrar el comprobante de pago para el concepto seleccionado.'
                : `Registrar el comprobante para los ${seleccionados.size} conceptos seleccionados.`}
            </DialogDescription>
          </DialogHeader>

          {/* Resumen de lo que se va a confirmar */}
          <div className="bg-gray-50 dark:bg-gray-800 border border-gray-200 dark:border-gray-700 rounded-lg p-3 space-y-1.5 text-sm">
            {pagos
              .filter((p) => seleccionados.has(p.detalle_op_id))
              .map((p) => (
                <div key={p.detalle_op_id} className="flex justify-between">
                  <span className="text-gray-600 dark:text-gray-300 truncate mr-2">
                    {p.concepto}
                  </span>
                  <span className="font-medium text-gray-800 dark:text-gray-200 flex-shrink-0">
                    {formatMoneda(p.valor)}
                  </span>
                </div>
              ))}
            <Separator className="my-1 dark:bg-gray-700" />
            <div className="flex justify-between font-semibold text-gray-900 dark:text-gray-100">
              <span>Total</span>
              <span>
                {formatMoneda(
                  pagos
                    .filter((p) => seleccionados.has(p.detalle_op_id))
                    .reduce((s, p) => s + Number(p.valor), 0),
                )}
              </span>
            </div>
          </div>

          <div className="space-y-4">
            {/* Fecha de pago */}
            <div className="space-y-1.5">
              <Label
                htmlFor="fecha_pago"
                className="text-sm font-medium text-gray-700 dark:text-gray-300"
              >
                Fecha de pago <span className="text-red-500">*</span>
              </Label>
              <Input
                id="fecha_pago"
                type="date"
                value={form.fecha_pago}
                onChange={(e) => setForm((f) => ({ ...f, fecha_pago: e.target.value }))}
                max={hoy()}
                className="text-sm"
              />
            </div>

            {/* Medio de pago */}
            <div className="space-y-1.5">
              <Label className="text-sm font-medium text-gray-700 dark:text-gray-300">
                Medio de pago
              </Label>
              <Select
                value={form.medio_pago}
                onValueChange={(v) =>
                  setForm((f) => ({ ...f, medio_pago: v as FormConfirmacion['medio_pago'] }))
                }
              >
                <SelectTrigger className="text-sm">
                  <SelectValue />
                </SelectTrigger>
                <SelectContent>
                  {MEDIOS_PAGO.map((m) => (
                    <SelectItem key={m.value} value={m.value} className="text-sm">
                      {m.label}
                    </SelectItem>
                  ))}
                </SelectContent>
              </Select>
            </div>

            {/* Número de comprobante */}
            <div className="space-y-1.5">
              <Label
                htmlFor="numero_comprobante"
                className="text-sm font-medium text-gray-700 dark:text-gray-300"
              >
                N° Comprobante / Referencia bancaria
              </Label>
              <Input
                id="numero_comprobante"
                placeholder="Ej: TRF-2025-001842"
                value={form.numero_comprobante}
                onChange={(e) =>
                  setForm((f) => ({ ...f, numero_comprobante: e.target.value }))
                }
                className="text-sm"
              />
            </div>

            {/* Observaciones */}
            <div className="space-y-1.5">
              <Label
                htmlFor="observaciones"
                className="text-sm font-medium text-gray-600 dark:text-gray-400"
              >
                Observaciones{' '}
                <span className="font-normal text-gray-400 dark:text-gray-500">(opcional)</span>
              </Label>
              <Textarea
                id="observaciones"
                placeholder="Notas del tesorero..."
                value={form.observaciones}
                onChange={(e) => setForm((f) => ({ ...f, observaciones: e.target.value }))}
                rows={2}
                className="text-sm resize-none"
              />
            </div>
          </div>

          {confirmarMutation.isError && (
            <Alert variant="destructive" className="py-2">
              <AlertCircle className="h-3.5 w-3.5" />
              <AlertDescription className="text-xs">
                {(confirmarMutation.error as Error)?.message ?? 'Error al confirmar.'}
              </AlertDescription>
            </Alert>
          )}

          <DialogFooter>
            <Button
              variant="outline"
              size="sm"
              onClick={() => setDialogAbierto(false)}
              disabled={confirmarMutation.isPending}
            >
              Cancelar
            </Button>
            <Button
              size="sm"
              onClick={handleConfirmar}
              disabled={confirmarMutation.isPending || !form.fecha_pago}
              className="bg-emerald-600 hover:bg-emerald-700 dark:bg-emerald-600 dark:hover:bg-emerald-500 text-white"
            >
              {confirmarMutation.isPending ? (
                <>
                  <RefreshCw className="h-3.5 w-3.5 mr-1.5 animate-spin" />
                  Confirmando...
                </>
              ) : (
                <>
                  <CheckCircle2 className="h-3.5 w-3.5 mr-1.5" />
                  Confirmar pago
                </>
              )}
            </Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>
    </div>
  )
}

export default PrestacionesPagosPage
