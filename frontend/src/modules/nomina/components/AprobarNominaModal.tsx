/**
 * Modal: Aprobar Periodo de Nomina
 *
 * Permite al usuario seleccionar la fecha de expedicion para la OP y PP
 * que se generaran automaticamente al aprobar el periodo.
 *
 * Valida que la fecha seleccionada:
 * - No sea un festivo colombiano
 * - No sea fin de semana
 * - Este dentro del rango del periodo
 * - Pertenezca a la vigencia fiscal
 *
 * Flujo:
 * 1. El CDP y RP ya existen (creados al calcular la nomina)
 * 2. Al aprobar, se certifican CDPs y expiden RPs
 * 3. Se crea OP y PP con la fecha de expedicion seleccionada
 */

import React, { useState, useEffect } from 'react'
import { useQuery } from '@tanstack/react-query'
import { Button } from '@/components/ui/button'
import { Badge } from '@/components/ui/badge'
import { Alert, AlertDescription } from '@/components/ui/alert'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'
import {
    Dialog,
    DialogContent,
    DialogDescription,
    DialogFooter,
    DialogHeader,
    DialogTitle,
} from '@/components/ui/dialog'
import { Switch } from '@/components/ui/switch'
import {
    CheckCircle2,
    Info,
    Loader2,
    XCircle,
    Calendar as CalendarIcon,
    FileText,
    AlertTriangle,
    ArrowRight,
    ShieldAlert,
} from 'lucide-react'
import { Popover, PopoverContent, PopoverTrigger } from '@/components/ui/popover'
import { Calendar } from '@/components/ui/calendar'
import type { PeriodoNomina } from '../types'
import { getErrorMessage } from '@/utils/getErrorMessage'
import { useValidarFecha } from '@/modules/configuracion/hooks/useDiasHabiles'
import { festivoService } from '@/modules/configuracion/services/festivoService'
import type { InfoFecha } from '@/modules/configuracion/types/festivo.types'
import { toISODateString } from '@/utils/dateUtils'
import { logger } from '@/utils/logger'

// ─────────────────────────────────────────────────────────────────────────────
// Tipos
// ─────────────────────────────────────────────────────────────────────────────
interface AprobarNominaModalProps {
    open: boolean
    onOpenChange: (open: boolean) => void
    periodo: PeriodoNomina
    /** Anio de la vigencia fiscal del periodo */
    vigenciaAnio: number
    /** Callback cuando el usuario confirma la fecha de expedicion y opciones de planilla */
    onConfirm: (fechaExpedicion: string, planillaPagoDiferido: boolean, fechaPagoPlanilla?: string) => void
    /** Si se esta procesando la aprobacion */
    isPending?: boolean
}

// ─────────────────────────────────────────────────────────────────────────────
// Helpers
// ─────────────────────────────────────────────────────────────────────────────

// Parsear YYYY-MM-DD como fecha local (no UTC) para evitar desfase de zona horaria
const parseFechaLocal = (dateStr: string): Date => {
    const [y, m, d] = dateStr.split('-').map(Number)
    return new Date(y, m - 1, d)
}

const formatCOP = (v: string | number | undefined) => {
    if (v === undefined || v === null) return '—'
    const n = typeof v === 'string' ? parseFloat(v) : v
    return new Intl.NumberFormat('es-CO', {
        style: 'currency',
        currency: 'COP',
        minimumFractionDigits: 2,
    }).format(n)
}

const formatDate = (date: string) => {
    return parseFechaLocal(date).toLocaleDateString('es-CO', {
        year: 'numeric',
        month: 'long',
        day: 'numeric',
    })
}

const formatDiaSemana = (fecha: string) => {
    return parseFechaLocal(fecha).toLocaleDateString('es-CO', { weekday: 'long' })
}

// ─────────────────────────────────────────────────────────────────────────────
// Componente
// ─────────────────────────────────────────────────────────────────────────────
export const AprobarNominaModal: React.FC<AprobarNominaModalProps> = ({
    open,
    onOpenChange,
    periodo,
    vigenciaAnio,
    onConfirm,
    isPending = false,
}) => {
    const [fechaExpedicion, setFechaExpedicion] = useState('')
    const [errorLocal, setErrorLocal] = useState<string | null>(null)
    const [validandoManual, setValidandoManual] = useState(false)
    const [calendarOpen, setCalendarOpen] = useState(false)
    const [planillaPagoDiferido, setPlanillaPagoDiferido] = useState(false)
    const [fechaPagoPlanilla, setFechaPagoPlanilla] = useState('')

    // Validar fecha con API de festivos colombianos
    const { data: infoFecha, isLoading: isValidando } = useValidarFecha(
        fechaExpedicion || null,
        !validandoManual // Solo usar el hook si no estamos validando manualmente
    )



    // Definir limites de fecha para validacion
    const minDate = `${vigenciaAnio}-01-01`
    const maxDate = `${vigenciaAnio}-12-31`

    // Parsear fecha YYYY-MM-DD sin desfase de zona horaria (usa helper de módulo)
    const parseLocalDate = (dateStr: string): Date | undefined => {
        if (!dateStr || dateStr.split('-').length !== 3) return undefined
        const [y, m, d] = dateStr.split('-').map(Number)
        if (isNaN(y) || isNaN(m) || isNaN(d)) return undefined
        return parseFechaLocal(dateStr)
    }

    // Funcion asincrona para buscar primer dia habil
    const buscarPrimerDiaHabil = async () => {
        setValidandoManual(true)
        setErrorLocal(null)

        // Empezar desde fecha fin del periodo hacia atras buscando un dia habil
        let fecha = periodo.fecha_fin || ''
        let maxIntentos = 15 // Maximo 15 dias hacia atras
        let fechaEncontrada = false

        while (maxIntentos > 0 && fecha >= periodo.fecha_inicio) {
            try {
                const info = await festivoService.validarFecha(fecha)

                if (info.es_dia_habil) {
                    setFechaExpedicion(fecha)
                    fechaEncontrada = true
                    setValidandoManual(false)
                    return
                }
                // Si hay sugerencia, usarla
                if (info.fecha_sugerida) {
                    setFechaExpedicion(info.fecha_sugerida)
                    fechaEncontrada = true
                    setValidandoManual(false)
                    return
                }
            } catch (error: unknown) {
                const errorMessage = getErrorMessage(error)
                logger.warn(`Error validando fecha ${fecha}:`, errorMessage)

                // Si es error 401/403, detener ya que es problema de autenticacion
                const status = (error instanceof Error && 'response' in error)
                    ? (error as { response?: { status?: number } }).response?.status
                    : undefined
                if (status === 401 || status === 403) {
                    setErrorLocal('Error de autenticacion. Por favor recargue la pagina.')
                    setValidandoManual(false)
                    return
                }
                // Si es error 400, puede ser error temporal - continuar buscando
            }

            // Ir un dia atras
            const fechaObj = new Date(fecha)
            fechaObj.setDate(fechaObj.getDate() - 1)
            fecha = toISODateString(fechaObj) || fecha
            maxIntentos--

            // Pequena pausa para no saturar el servidor con multiples peticiones rapidas
            await new Promise(resolve => setTimeout(resolve, 100))
        }

        // Si no encontro dia habil, pre-seleccionar fecha fin y dejar que el usuario cambie si es necesario
        // No mostrar error por defecto para permitir interaccion
        if (!fechaEncontrada) {
            setFechaExpedicion(periodo.fecha_fin || '')
            // Limpiar cualquier error previo para que el usuario pueda interagir
            setErrorLocal(null)
        }
        setValidandoManual(false)
    }

    // Resetear cuando se abre el modal
    useEffect(() => {
        if (open) {
            setErrorLocal(null)
            setPlanillaPagoDiferido(false)
            setFechaPagoPlanilla('')
            // Buscar primer dia habil al abrir
            buscarPrimerDiaHabil()
        }
    }, [open, periodo])

    const validar = (): boolean => {
        // Validaciones locales
        if (!fechaExpedicion) {
            setErrorLocal('Debe ingresar una fecha de expedicion.')
            return false
        }

        const partes = fechaExpedicion.split('-')
        const anioIngresado = parseInt(partes[0], 10)
        if (anioIngresado !== vigenciaAnio) {
            setErrorLocal(
                `La fecha debe pertenecer a la vigencia ${vigenciaAnio}. ` +
                `Ingreso una fecha del anio ${anioIngresado}.`
            )
            return false
        }

        // Verificar que este dentro del periodo
        if (fechaExpedicion < periodo.fecha_inicio || fechaExpedicion > periodo.fecha_fin) {
            setErrorLocal(
                `La fecha debe estar dentro del periodo: ` +
                `${formatDate(periodo.fecha_inicio)} al ${formatDate(periodo.fecha_fin)}.`
            )
            return false
        }

        // Validacion con API de festivos
        if (infoFecha) {
            if (!infoFecha.es_dia_habil) {
                const mensajeError = infoFecha.nombre_festivo
                    ? `La fecha seleccionada es festivo: ${infoFecha.nombre_festivo}`
                    : infoFecha.es_fin_de_semana
                        ? `La fecha seleccionada es fin de semana (${infoFecha.dia_semana})`
                        : 'La fecha seleccionada no es un dia habil.'

                if (infoFecha.fecha_sugerida) {
                    setErrorLocal(
                        `${mensajeError}. Fecha sugerida: ${formatDate(infoFecha.fecha_sugerida)}`
                    )
                } else {
                    setErrorLocal(mensajeError)
                }
                return false
            }
        } else if (!validandoManual && !isValidando) {
            // Si no estamos validando manualmente y no hay infoFecha
            // puede ser que hubo un error en la validacion
            setErrorLocal(
                'No se pudo validar la fecha. Intente seleccionar otra fecha.'
            )
            return false
        }

        setErrorLocal(null)
        return true
    }

    const handleConfirm = () => {
        if (validar()) {
            onConfirm(
                fechaExpedicion,
                planillaPagoDiferido,
                planillaPagoDiferido && fechaPagoPlanilla ? fechaPagoPlanilla : undefined,
            )
        }
    }

    const usarSugerencia = () => {
        if (infoFecha?.fecha_sugerida) {
            setFechaExpedicion(infoFecha.fecha_sugerida)
            setErrorLocal(null)
        }
    }

    // ── Render ──────────────────────────────────────────────────────────────────
    return (
        <Dialog open={open} onOpenChange={onOpenChange}>
            <DialogContent className="max-w-2xl">
                {/* ── Header ── */}
                <DialogHeader>
                    <DialogTitle className="flex items-center gap-2">
                        <CheckCircle2 className="h-5 w-5 text-green-600" />
                        Aprobar Periodo — {periodo.codigo}
                    </DialogTitle>
                    <DialogDescription asChild>
                        <div className="text-sm text-muted-foreground space-y-2 pt-1">
                            <p>
                                Al aprobar el periodo se realizaran las siguientes acciones:
                            </p>
                            <ul className="list-disc list-inside space-y-1 text-xs ml-2">
                                <li>Se <strong>certificaran los CDPs</strong> (ELABORADO → CERTIFICADO)</li>
                                <li>Se <strong>expediran los RPs</strong> (BORRADOR → EXPEDIDO)</li>
                                <li>Se <strong>creara la OP</strong> (Obligacion Presupuestal)</li>
                                <li>Se <strong>creara el PP</strong> (Pago Presupuestal)</li>
                            </ul>
                            <p className="text-xs text-amber-700 dark:text-amber-400">
                                <AlertTriangle className="h-3 w-3 inline mr-1" />
                                La fecha de expedicion de OP y PP debe ser un <strong>dia habil</strong> en Colombia.
                            </p>
                        </div>
                    </DialogDescription>
                </DialogHeader>

                {/* ── Body ── */}
                <div className="space-y-4 py-2">

                    {/* Resumen del periodo */}
                    <div className="rounded-lg border bg-muted/30 p-3 text-sm grid grid-cols-2 gap-x-6 gap-y-1">
                        <div><span className="text-muted-foreground">Periodo:</span> {periodo.codigo}</div>
                        <div><span className="text-muted-foreground">Estado:</span>{' '}
                            <Badge variant="outline" className="bg-yellow-100 text-yellow-800 border-yellow-200">
                                Calculado
                            </Badge>
                        </div>
                        <div><span className="text-muted-foreground">Vigencia:</span> {vigenciaAnio}</div>
                        <div>
                            <span className="text-muted-foreground">Empleados:</span> {periodo.total_empleados ?? '—'}
                        </div>
                        <div className="col-span-2">
                            <span className="text-muted-foreground">Neto a pagar:</span>{' '}
                            <strong>{formatCOP(periodo.total_neto_pagar)}</strong>
                        </div>
                    </div>

                    {/* Fecha del periodo */}
                    <div className="rounded-lg border border-blue-200 bg-blue-50 dark:bg-blue-950/20 p-3 text-sm">
                        <div className="flex items-center gap-2 mb-2">
                            <FileText className="h-4 w-4 text-blue-600" />
                            <span className="font-semibold text-blue-800 dark:text-blue-300">
                                Documentos existentes (CDP/RP)
                            </span>
                        </div>
                        <p className="text-xs text-blue-700 dark:text-blue-400">
                            Los CDPs y RPs ya fueron creados al calcular la nomina.
                            Solo se certificaran y expediran.
                        </p>
                    </div>

                    {/* Campo de fecha de expedicion */}
                    <div className="space-y-2 rounded-lg border border-green-200 bg-green-50 dark:bg-green-950/20 p-4">
                        <div className="flex items-center gap-2 mb-3">
                            <CalendarIcon className="h-4 w-4 text-green-600" />
                            <Label htmlFor="fecha_expedicion" className="font-semibold text-green-800 dark:text-green-300">
                                Fecha de Expedicion para OP y PP
                            </Label>
                            {isValidando && <Loader2 className="h-4 w-4 animate-spin text-muted-foreground" />}
                        </div>

                        <div className="space-y-1">
                            <div className="flex items-center gap-2">
                                <Input
                                    id="fecha_expedicion"
                                    type="date"
                                    value={fechaExpedicion}
                                    onChange={(e) => {
                                        setFechaExpedicion(e.target.value)
                                        setErrorLocal(null)
                                    }}
                                    min={minDate}
                                    max={maxDate}
                                    disabled={isValidando || validandoManual}
                                    className={`flex-1 ${errorLocal ? 'border-red-400 focus:ring-red-400' : ''}`}
                                />
                                <Popover open={calendarOpen} onOpenChange={setCalendarOpen}>
                                    <PopoverTrigger asChild>
                                        <Button
                                            type="button"
                                            variant="outline"
                                            size="icon"
                                            className="h-9 w-9 shrink-0 border-green-300 hover:bg-green-100 hover:border-green-400"
                                            disabled={isValidando || validandoManual}
                                            title="Abrir calendario"
                                        >
                                            <CalendarIcon className="h-4 w-4 text-green-700" />
                                        </Button>
                                    </PopoverTrigger>
                                    <PopoverContent className="w-auto p-3" align="end" side="bottom">
                                        <div className="[--cell-size:2.75rem]">
                                            <Calendar
                                                mode="single"
                                                selected={parseLocalDate(fechaExpedicion)}
                                                onSelect={(date) => {
                                                    if (date) {
                                                        const y = date.getFullYear()
                                                        const m = String(date.getMonth() + 1).padStart(2, '0')
                                                        const d = String(date.getDate()).padStart(2, '0')
                                                        setFechaExpedicion(`${y}-${m}-${d}`)
                                                        setErrorLocal(null)
                                                        setCalendarOpen(false)
                                                    }
                                                }}
                                                disabled={(date) => {
                                                    const min = parseLocalDate(minDate)
                                                    const max = parseLocalDate(maxDate)
                                                    return Boolean(
                                                        (min && date < min) || (max && date > max)
                                                    )
                                                }}
                                                defaultMonth={
                                                    parseLocalDate(fechaExpedicion) ??
                                                    parseLocalDate(periodo.fecha_fin) ??
                                                    new Date()
                                                }
                                                autoFocus
                                            />
                                        </div>
                                    </PopoverContent>
                                </Popover>
                            </div>
                            <p className="text-xs text-muted-foreground">
                                Rango permitido: 01/01/{vigenciaAnio} — 31/12/{vigenciaAnio}
                            </p>
                            <p className="text-xs text-muted-foreground">
                                Rango del periodo: {formatDate(periodo.fecha_inicio)} — {formatDate(periodo.fecha_fin)}
                            </p>
                        </div>

                        {/* Indicador de estado de la fecha */}
                        {infoFecha && (
                            <div className={`mt-3 rounded p-2 text-xs ${
                                infoFecha.es_dia_habil
                                    ? 'bg-green-100 text-green-800 border border-green-300'
                                    : 'bg-red-100 text-red-800 border border-red-300'
                            }`}>
                                <div className="flex items-center gap-2">
                                    {infoFecha.es_dia_habil ? (
                                        <CheckCircle2 className="h-4 w-4" />
                                    ) : (
                                        <XCircle className="h-4 w-4" />
                                    )}
                                    <span className="font-semibold">
                                        {formatDiaSemana(fechaExpedicion)}
                                    </span>
                                    {infoFecha.nombre_festivo && (
                                        <Badge variant="outline" className="ml-2 bg-white/50">
                                            {infoFecha.nombre_festivo}
                                        </Badge>
                                    )}
                                </div>
                            </div>
                        )}

                        {/* Sugerencia de fecha habil */}
                        {infoFecha && !infoFecha.es_dia_habil && infoFecha.fecha_sugerida && (
                            <div className="mt-3 rounded-lg bg-amber-50 border border-amber-300 p-3 text-xs">
                                <div className="flex items-center justify-between gap-3">
                                    <div className="flex-1">
                                        <div className="flex items-center gap-2 mb-1">
                                            <Info className="h-4 w-4 text-amber-600" />
                                            <span className="font-semibold text-amber-800">
                                                Fecha sugerida (proximo dia habil):
                                            </span>
                                        </div>
                                        <div className="text-amber-700">
                                            {formatDiaSemana(infoFecha.fecha_sugerida)}, {formatDate(infoFecha.fecha_sugerida)}
                                        </div>
                                    </div>
                                    <Button
                                        type="button"
                                        variant="outline"
                                        size="sm"
                                        onClick={usarSugerencia}
                                        className="border-amber-400 text-amber-700 hover:bg-amber-100"
                                    >
                                        <ArrowRight className="h-4 w-4 mr-1" />
                                        Usar
                                    </Button>
                                </div>
                            </div>
                        )}
                    </div>

                    {/* Pago diferido de Planilla PILA */}
                    <div className="space-y-3 rounded-lg border border-orange-200 bg-orange-50 dark:bg-orange-950/20 p-4">
                        <div className="flex items-center justify-between gap-3">
                            <div className="flex items-center gap-2">
                                <ShieldAlert className="h-4 w-4 text-orange-600" />
                                <Label htmlFor="planilla-diferida" className="font-semibold text-orange-800 dark:text-orange-300 cursor-pointer">
                                    Planilla PILA en fecha diferida
                                </Label>
                            </div>
                            <Switch
                                id="planilla-diferida"
                                checked={planillaPagoDiferido}
                                onCheckedChange={(checked) => {
                                    setPlanillaPagoDiferido(checked)
                                    if (!checked) setFechaPagoPlanilla('')
                                }}
                            />
                        </div>
                        <p className="text-xs text-orange-700 dark:text-orange-400">
                            {planillaPagoDiferido
                                ? 'La planilla de seguridad social se liquidara pero el pago se registrara en una fecha posterior.'
                                : 'La planilla PILA se pagara en la misma fecha de expedicion de la nomina (comportamiento predeterminado).'}
                        </p>
                        {planillaPagoDiferido && (
                            <div className="space-y-1 pt-1">
                                <Label className="text-xs text-orange-700 dark:text-orange-400">
                                    Fecha prevista de pago planilla (opcional)
                                </Label>
                                <Input
                                    type="date"
                                    value={fechaPagoPlanilla}
                                    onChange={(e) => setFechaPagoPlanilla(e.target.value)}
                                    placeholder="Dejar en blanco si no se conoce aun"
                                    className="bg-white dark:bg-orange-950/40 border-orange-300 focus:ring-orange-400"
                                />
                                <p className="text-xs text-muted-foreground">
                                    Si no ingresa una fecha, podra registrarla posteriormente desde la vista del periodo.
                                </p>
                            </div>
                        )}
                    </div>

                    {/* Error local */}
                    {errorLocal && (
                        <Alert variant="destructive">
                            <XCircle className="h-4 w-4" />
                            <AlertDescription>{errorLocal}</AlertDescription>
                        </Alert>
                    )}

                    {/* Info de documentos a crear */}
                    <div className="rounded-lg border border-green-300 bg-green-50 dark:bg-green-950/20 p-3 text-sm">
                        <div className="flex items-center gap-2 font-semibold text-green-800 dark:text-green-300 mb-2">
                            <CheckCircle2 className="h-4 w-4" />
                            Documentos que se crearan:
                        </div>
                        <div className="text-xs text-green-700 dark:text-green-400 space-y-1">
                            <div className="flex justify-between">
                                <span>OP (Obligacion Presupuestal):</span>
                                <span className="font-semibold">{formatCOP(periodo.total_neto_pagar)}</span>
                            </div>
                            <div className="flex justify-between">
                                <span>PP (Pago Presupuestal):</span>
                                <span className="font-semibold">{formatCOP(periodo.total_neto_pagar)}</span>
                            </div>
                            <div className="pt-2 border-t border-green-300 dark:border-green-700 mt-2">
                                <span className="text-muted-foreground">Fecha de expedicion:</span>{' '}
                                <strong className="text-green-800 dark:text-green-300">
                                    {fechaExpedicion ? `${formatDiaSemana(fechaExpedicion)}, ${formatDate(fechaExpedicion)}` : '—'}
                                </strong>
                            </div>
                        </div>
                    </div>
                </div>

                {/* ── Footer ── */}
                <DialogFooter className="gap-2 pt-2 border-t">
                    <Button
                        variant="outline"
                        onClick={() => onOpenChange(false)}
                        disabled={isPending}
                    >
                        Cancelar
                    </Button>
                    <Button
                        onClick={handleConfirm}
                        disabled={
                            isPending ||
                            !fechaExpedicion ||
                            isValidando ||
                            validandoManual ||
                            errorLocal !== null ||
                            (infoFecha && !infoFecha.es_dia_habil)
                        }
                        className="bg-green-600 hover:bg-green-700 text-white"
                    >
                        {isPending ? (
                            <>
                                <Loader2 className="h-4 w-4 animate-spin mr-2" />
                                Aprobando...
                            </>
                        ) : (
                            <>
                                <CheckCircle2 className="h-4 w-4 mr-2" />
                                Aprobar y crear documentos
                            </>
                        )}
                    </Button>
                </DialogFooter>
            </DialogContent>
        </Dialog>
    )
}
