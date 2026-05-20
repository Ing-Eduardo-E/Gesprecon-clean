/**
 * Modal: Confirmar Pago de Nómina
 *
 * Permite al tesorero revisar el archivo de dispersión bancaria
 * (empleado + banco + cuenta + neto a pagar) antes de confirmar
 * que la transferencia masiva o emisión de cheques fue ejecutada.
 *
 * Flujo:
 * 1. GET /nomina/periodos/{id}/dispersion-bancaria/ → tabla de empleados
 * 2. El tesorero revisa y opcionalmente descarga CSV
 * 3. POST /nomina/periodos/{id}/confirmar-pago/ → PP ELABORADO → PAGADO
 */

import React, { useState } from 'react'
import { useQuery, useMutation } from '@tanstack/react-query'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'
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
    DialogDescription,
    DialogFooter,
    DialogHeader,
    DialogTitle,
} from '@/components/ui/dialog'
import {
    Table,
    TableBody,
    TableCell,
    TableHead,
    TableHeader,
    TableRow,
} from '@/components/ui/table'
import {
    AlertTriangle,
    CheckCircle2,
    Download,
    Loader2,
    XCircle,
    Banknote,
} from 'lucide-react'
import { periodoNominaService } from '../services/periodoNominaService'
import type { PeriodoNomina, DispersionEmpleado } from '../types'
import { getErrorMessage } from '@/utils/getErrorMessage'
import { getTodayISO } from '@/utils/dateUtils'

// ─────────────────────────────────────────────────────────────────────────────
// Helpers
// ─────────────────────────────────────────────────────────────────────────────

const formatCOP = (valor: number) =>
    new Intl.NumberFormat('es-CO', {
        style: 'currency',
        currency: 'COP',
        minimumFractionDigits: 2,
        maximumFractionDigits: 2,
    }).format(valor)

const hoy = (): string => getTodayISO()

type MedioPago = 'TRANSFERENCIA' | 'CHEQUE' | 'CONSIGNACION' | 'EFECTIVO' | 'NOTA_CREDITO'

const MEDIOS_PAGO: { value: MedioPago; label: string }[] = [
    { value: 'TRANSFERENCIA', label: 'Transferencia Bancaria' },
    { value: 'CHEQUE', label: 'Cheque' },
    { value: 'CONSIGNACION', label: 'Consignación Bancaria' },
    { value: 'EFECTIVO', label: 'Efectivo' },
    { value: 'NOTA_CREDITO', label: 'Nota Crédito' },
]

const COMPROBANTE_META: Record<MedioPago, { label: string; placeholder: string }> = {
    TRANSFERENCIA: { label: 'Ref. Bancaria / N.° Transferencia', placeholder: 'Ej: TRF-2025-001' },
    CHEQUE: { label: 'N.° de Cheque', placeholder: 'Ej: CHQ-001234' },
    CONSIGNACION: { label: 'N.° de Consignación', placeholder: 'Ej: CONS-2025-001' },
    EFECTIVO: { label: 'N.° Recibo de Caja', placeholder: 'Ej: RC-2025-001' },
    NOTA_CREDITO: { label: 'N.° Nota Crédito', placeholder: 'Ej: NC-2025-001' },
}

// ─────────────────────────────────────────────────────────────────────────────
// Props
// ─────────────────────────────────────────────────────────────────────────────

interface ConfirmarPagoNominaModalProps {
    open: boolean
    onOpenChange: (open: boolean) => void
    periodo: PeriodoNomina
    onSuccess: () => void
}

// ─────────────────────────────────────────────────────────────────────────────
// Componente
// ─────────────────────────────────────────────────────────────────────────────

export function ConfirmarPagoNominaModal({
    open,
    onOpenChange,
    periodo,
    onSuccess,
}: ConfirmarPagoNominaModalProps) {
    const [fechaPago, setFechaPago] = useState<string>(hoy())
    const [medioPago, setMedioPago] = useState<MedioPago>('TRANSFERENCIA')
    const [numeroComprobante, setNumeroComprobante] = useState<string>('')
    const [observaciones, setObservaciones] = useState<string>('')
    const [resultado, setResultado] = useState<{
        confirmados: string[]
        errores: string[]
        mensaje: string
    } | null>(null)

    // ─── Cargar dispersión ────────────────────────────────────────────────────
    const {
        data: dispersion,
        isLoading: cargandoDispersion,
        error: errorDispersion,
    } = useQuery({
        queryKey: ['dispersion-bancaria', periodo.id],
        queryFn: () => periodoNominaService.dispersionBancaria(periodo.id),
        enabled: open,
        staleTime: 30_000,
    })

    // ─── Mutación confirmar pago ──────────────────────────────────────────────
    const { mutate: confirmarPago, isPending } = useMutation({
        mutationFn: () =>
            periodoNominaService.confirmarPago(periodo.id, {
                fecha_pago: fechaPago,
                medio_pago: medioPago,
                numero_comprobante: numeroComprobante || undefined,
                observaciones: observaciones || undefined,
            }),
        onSuccess: (data) => {
            const confirmados = data.confirmados ?? []
            const errores = data.errores ?? []
            setResultado({
                confirmados,
                errores,
                mensaje: data.mensaje,
            })
            if (errores.length === 0) {
                onSuccess()
            }
        },
        onError: (error) => {
            setResultado({
                confirmados: [],
                errores: [getErrorMessage(error)],
                mensaje: 'Error al confirmar el pago.',
            })
        },
    })

    const empleadosSinBanco =
        dispersion?.empleados.filter(
            (e: DispersionEmpleado) => !e.banco || !e.numero_cuenta,
        ) ?? []

    const puedeCerrar = !isPending

    return (
        <Dialog open={open} onOpenChange={puedeCerrar ? onOpenChange : undefined}>
            <DialogContent className="max-w-4xl max-h-[90vh] overflow-y-auto">
                <DialogHeader>
                    <DialogTitle className="flex items-center gap-2 text-lg">
                        <Banknote className="h-5 w-5 text-nomin-icon-pay" />
                        Confirmar Pago de Nómina
                    </DialogTitle>
                    <DialogDescription>
                        Período{' '}
                        <span className="font-semibold">{periodo.codigo}</span>
                        {' — '}revise la dispersión bancaria antes de confirmar.
                    </DialogDescription>
                </DialogHeader>

                {/* ── Alerta empleados sin datos bancarios ── */}
                {empleadosSinBanco.length > 0 && !resultado && (
                    <Alert variant="destructive">
                        <AlertTriangle className="h-4 w-4" />
                        <AlertDescription>
                            <strong>{empleadosSinBanco.length} empleado(s)</strong> no
                            tienen datos bancarios completos. La transferencia no podrá
                            procesarse para ellos.{' '}
                            <ul className="mt-1 list-disc list-inside text-xs">
                                {empleadosSinBanco.map((e: DispersionEmpleado) => (
                                    <li key={e.cedula}>
                                        {e.nombre} — {e.cedula}
                                    </li>
                                ))}
                            </ul>
                        </AlertDescription>
                    </Alert>
                )}

                {/* ── Resultado de confirmación ── */}
                {resultado && (
                    <Alert
                        variant={resultado.errores.length > 0 ? 'destructive' : 'default'}
                        className={
                            resultado.errores.length === 0
                                ? 'border-nomin-success-border bg-nomin-success-bg'
                                : ''
                        }
                    >
                        {resultado.errores.length === 0 ? (
                            <CheckCircle2 className="h-4 w-4 text-nomin-success-text" />
                        ) : (
                            <XCircle className="h-4 w-4" />
                        )}
                        <AlertDescription>
                            <p className="font-semibold">{resultado.mensaje}</p>
                            {resultado.errores.length > 0 && (
                                <ul className="mt-1 list-disc list-inside text-xs">
                                    {resultado.errores.map((e, i) => (
                                        <li key={i}>{e}</li>
                                    ))}
                                </ul>
                            )}
                        </AlertDescription>
                    </Alert>
                )}

                {/* ── Tabla de dispersión ── */}
                {cargandoDispersion && (
                    <div className="flex items-center justify-center py-8 gap-2 text-muted-foreground">
                        <Loader2 className="h-5 w-5 animate-spin" />
                        Cargando dispersión bancaria...
                    </div>
                )}

                {errorDispersion && (
                    <Alert variant="destructive">
                        <XCircle className="h-4 w-4" />
                        <AlertDescription>
                            Error al cargar la dispersión: {getErrorMessage(errorDispersion)}
                        </AlertDescription>
                    </Alert>
                )}

                {dispersion && !cargandoDispersion && (
                    <div className="space-y-3">
                        {/* Resumen */}
                        <div className="flex items-center justify-between text-sm text-muted-foreground">
                            <span>
                                {dispersion.total_empleados} empleado(s) — Total neto:{' '}
                                <span className="font-semibold text-foreground">
                                    {formatCOP(dispersion.total_neto)}
                                </span>
                            </span>
                            <Button
                                variant="outline"
                                size="sm"
                                onClick={() =>
                                    periodoNominaService.descargarDispersionCSV(periodo.id)
                                }
                                className="gap-1"
                                disabled={isPending}
                            >
                                <Download className="h-4 w-4" />
                                Descargar CSV
                            </Button>
                        </div>

                        {/* Tabla */}
                        <div className="rounded-md border max-h-60 overflow-y-auto">
                            <Table>
                                <TableHeader>
                                    <TableRow>
                                        <TableHead>Cédula</TableHead>
                                        <TableHead>Nombre</TableHead>
                                        <TableHead>Banco</TableHead>
                                        <TableHead>Tipo</TableHead>
                                        <TableHead>No. Cuenta</TableHead>
                                        <TableHead className="text-right">Neto a Pagar</TableHead>
                                    </TableRow>
                                </TableHeader>
                                <TableBody>
                                    {dispersion.empleados.map(
                                        (emp: DispersionEmpleado) => (
                                            <TableRow
                                                key={emp.cedula}
                                                className={
                                                    !emp.banco || !emp.numero_cuenta
                                                        ? 'bg-nomin-error-row'
                                                        : ''
                                                }
                                            >
                                                <TableCell className="font-mono text-xs">
                                                    {emp.cedula}
                                                </TableCell>
                                                <TableCell className="text-sm">
                                                    {emp.nombre}
                                                </TableCell>
                                                <TableCell className="text-sm">
                                                    {emp.banco || (
                                                        <span className="text-nomin-error-text text-xs italic">
                                                            Sin banco
                                                        </span>
                                                    )}
                                                </TableCell>
                                                <TableCell className="text-xs text-muted-foreground uppercase">
                                                    {emp.tipo_cuenta || '—'}
                                                </TableCell>
                                                <TableCell className="font-mono text-xs">
                                                    {emp.numero_cuenta || (
                                                        <span className="text-nomin-error-text italic">
                                                            Sin cuenta
                                                        </span>
                                                    )}
                                                </TableCell>
                                                <TableCell className="text-right font-semibold">
                                                    {formatCOP(emp.neto_pagar)}
                                                </TableCell>
                                            </TableRow>
                                        ),
                                    )}
                                </TableBody>
                            </Table>
                        </div>
                    </div>
                )}

                {/* ── Campos de confirmación ── */}
                {!resultado && (
                    <div className="grid grid-cols-1 sm:grid-cols-2 gap-4 pt-2">
                        {/* Fila 1: Fecha de Pago | Medio de Pago */}
                        <div className="space-y-1">
                            <Label htmlFor="fecha-pago">Fecha de Pago</Label>
                            <Input
                                id="fecha-pago"
                                type="date"
                                value={fechaPago}
                                onChange={(e) => setFechaPago(e.target.value)}
                                disabled={isPending}
                            />
                        </div>
                        <div className="space-y-1">
                            <Label htmlFor="medio-pago">Medio de Pago</Label>
                            <Select
                                value={medioPago}
                                onValueChange={(v) => setMedioPago(v as MedioPago)}
                                disabled={isPending}
                            >
                                <SelectTrigger id="medio-pago">
                                    <SelectValue />
                                </SelectTrigger>
                                <SelectContent>
                                    {MEDIOS_PAGO.map((m) => (
                                        <SelectItem key={m.value} value={m.value}>
                                            {m.label}
                                        </SelectItem>
                                    ))}
                                </SelectContent>
                            </Select>
                        </div>
                        {/* Fila 2: N.° Comprobante | Observaciones */}
                        <div className="space-y-1">
                            <Label htmlFor="num-comprobante">
                                {COMPROBANTE_META[medioPago].label}{' '}
                                <span className="text-muted-foreground">(opcional)</span>
                            </Label>
                            <Input
                                id="num-comprobante"
                                placeholder={COMPROBANTE_META[medioPago].placeholder}
                                value={numeroComprobante}
                                onChange={(e) => setNumeroComprobante(e.target.value)}
                                disabled={isPending}
                            />
                        </div>
                        <div className="space-y-1">
                            <Label htmlFor="observaciones">
                                Observaciones{' '}
                                <span className="text-muted-foreground">(opcional)</span>
                            </Label>
                            <Input
                                id="observaciones"
                                placeholder="Notas para el registro contable"
                                value={observaciones}
                                onChange={(e) => setObservaciones(e.target.value)}
                                disabled={isPending}
                            />
                        </div>
                    </div>
                )}

                <DialogFooter className="pt-2">
                    <Button
                        variant="outline"
                        onClick={() => onOpenChange(false)}
                        disabled={isPending}
                    >
                        {resultado ? 'Cerrar' : 'Cancelar'}
                    </Button>
                    {!resultado && (
                        <Button
                            onClick={() => confirmarPago()}
                            disabled={
                                isPending ||
                                cargandoDispersion ||
                                !fechaPago ||
                                !dispersion ||
                                dispersion.total_empleados === 0
                            }
                            className="gap-2 bg-nomin-confirm-btn hover:bg-nomin-confirm-btn/85 text-white"
                        >
                            {isPending ? (
                                <>
                                    <Loader2 className="h-4 w-4 animate-spin" />
                                    Confirmando...
                                </>
                            ) : (
                                <>
                                    <CheckCircle2 className="h-4 w-4" />
                                    Confirmar Pago
                                </>
                            )}
                        </Button>
                    )}
                </DialogFooter>
            </DialogContent>
        </Dialog>
    )
}

export default ConfirmarPagoNominaModal
