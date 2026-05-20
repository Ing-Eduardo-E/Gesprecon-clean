/**
 * Componente: Tabla de Cronograma de Pagos de OP
 *
 * Muestra las cuotas del cronograma heredado desde el RP,
 * con indicadores visuales de estado, fechas y valores.
 */
import React from 'react'
import { Badge } from '@/components/ui/badge'
import { Button } from '@/components/ui/button'
import {
    Table,
    TableBody,
    TableCell,
    TableHead,
    TableHeader,
    TableRow,
    TableFooter,
} from '@/components/ui/table'
import {
    Tooltip,
    TooltipContent,
    TooltipProvider,
    TooltipTrigger,
} from '@/components/ui/tooltip'
import { Skeleton } from '@/components/ui/skeleton'
import { Check, AlertTriangle, Clock, XCircle, Calendar } from 'lucide-react'
import { formatCurrency, formatDate } from '@/lib/utils/formatters'
import type { CuotaCronogramaOP, EstadoCuotaOP } from '../types/cronograma.types'

interface TablaCronogramaOPProps {
    cuotas: CuotaCronogramaOP[]
    loading?: boolean
    onMarcarPagada?: (cuotaId: number) => void
    showActions?: boolean
}

/**
 * Obtiene el Badge apropiado según el estado de la cuota
 */
const getEstadoBadge = (estado: EstadoCuotaOP, estaVencida: boolean) => {
    if (estado === 'PAGADA') {
        return (
            <Badge className="bg-green-100 dark:bg-green-900/40 text-green-800 dark:text-green-300 border-green-200 dark:border-green-700 hover:bg-green-100 dark:hover:bg-green-900/50">
                <Check className="w-3 h-3 mr-1" />
                Pagada
            </Badge>
        )
    }
    if (estaVencida || estado === 'VENCIDA') {
        return (
            <Badge variant="destructive" className="bg-red-100 dark:bg-red-900/40 text-red-800 dark:text-red-300 border-red-200 dark:border-red-700 hover:bg-red-100 dark:hover:bg-red-900/50">
                <AlertTriangle className="w-3 h-3 mr-1" />
                Vencida
            </Badge>
        )
    }
    if (estado === 'PENDIENTE') {
        return (
            <Badge className="bg-amber-100 dark:bg-amber-900/40 text-amber-800 dark:text-amber-300 border-amber-200 dark:border-amber-700 hover:bg-amber-100 dark:hover:bg-amber-900/50">
                <Clock className="w-3 h-3 mr-1" />
                Pendiente
            </Badge>
        )
    }
    if (estado === 'ANULADA') {
        return (
            <Badge variant="secondary" className="bg-gray-100 dark:bg-gray-800 text-gray-600 dark:text-gray-400 border-gray-200 dark:border-gray-700 hover:bg-gray-100 dark:hover:bg-gray-800">
                <XCircle className="w-3 h-3 mr-1" />
                Anulada
            </Badge>
        )
    }
    return <Badge>{estado}</Badge>
}

/**
 * Obtiene el indicador de días hasta el pago
 */
const getDiasIndicador = (diasHastaPago: number, estado: EstadoCuotaOP) => {
    if (estado === 'PAGADA' || estado === 'ANULADA') {
        return <span className="text-gray-400 dark:text-gray-500">-</span>
    }

    if (diasHastaPago <= 0) {
        return (
            <span className="text-red-600 dark:text-red-400 font-medium">
                ¡Vencido!
            </span>
        )
    }

    if (diasHastaPago <= 7) {
        return (
            <span className="text-amber-600 dark:text-amber-400 font-medium">
                {diasHastaPago} días
            </span>
        )
    }

    return (
        <span className="text-pres-text-secondary">
        </span>
    )
}

/**
 * Skeleton de carga para la tabla
 */
const TablaSkeleton = () => (
    <div className="space-y-3">
        {[1, 2, 3, 4].map((i) => (
            <div key={i} className="flex items-center space-x-4">
                <Skeleton className="h-4 w-12" />
                <Skeleton className="h-4 w-40" />
                <Skeleton className="h-4 w-24" />
                <Skeleton className="h-4 w-16" />
                <Skeleton className="h-4 w-24" />
                <Skeleton className="h-4 w-20" />
            </div>
        ))}
    </div>
)

export const TablaCronogramaOP: React.FC<TablaCronogramaOPProps> = ({
    cuotas,
    loading = false,
    onMarcarPagada,
    showActions = false,
}) => {
    if (loading) {
        return (
            <div className="bg-pres-bg-card rounded-lg border border-pres-border p-4 transition-colors">
                <TablaSkeleton />
            </div>
        )
    }

    if (!cuotas || cuotas.length === 0) {
        return (
            <div className="bg-pres-bg-card rounded-lg border border-pres-border p-8 text-center transition-colors">
                <Calendar className="w-12 h-12 text-gray-300 dark:text-gray-600 mx-auto mb-3" />
                <p className="text-pres-text-muted text-lg font-medium">
                    No hay cuotas en el cronograma
                </p>
                <p className="text-gray-400 dark:text-gray-500 text-sm mt-1">
                    El cronograma de pagos no ha sido heredado o está vacío
                </p>
            </div>
        )
    }

    // Calcular totales
    const totalValor = cuotas.reduce(
        (sum, cuota) => sum + parseFloat(cuota.valor_cuota),
        0
    )
    const totalPorcentaje = cuotas.reduce(
        (sum, cuota) => sum + parseFloat(cuota.porcentaje_cuota),
        0
    )

    return (
        <div className="bg-white dark:bg-slate-900 rounded-lg border dark:border-slate-700 overflow-hidden">
            <TooltipProvider>
                <Table>
                    <TableHeader>
                        <TableRow>
                            <TableHead className="w-16 text-center font-semibold">
                                Cuota
                            </TableHead>
                            <TableHead className="font-semibold">Descripción</TableHead>
                            <TableHead className="text-right font-semibold">Valor</TableHead>
                            <TableHead className="w-20 text-right font-semibold">%</TableHead>
                            <TableHead className="font-semibold">Fecha Programada</TableHead>
                            <TableHead className="font-semibold">Fecha Real</TableHead>
                            <TableHead className="w-28 font-semibold">Estado</TableHead>
                            <TableHead className="w-24 text-right font-semibold">Días</TableHead>
                            {showActions && (
                                <TableHead className="w-24 text-center font-semibold">
                                    Acciones
                                </TableHead>
                            )}
                        </TableRow>
                    </TableHeader>
                    <TableBody>
                        {cuotas.map((cuota) => (
                            <TableRow
                                key={cuota.id}
                                className={`
                  ${cuota.esta_vencida && cuota.estado === 'PENDIENTE'
                                        ? 'bg-red-50 dark:bg-red-900/20 hover:bg-red-100 dark:hover:bg-red-900/30'
                                        : ''}
                `}
                            >
                                <TableCell className="text-center font-bold text-slate-900 dark:text-slate-100">
                                    {cuota.numero_cuota}
                                </TableCell>
                                <TableCell className="max-w-xs">
                                    <Tooltip>
                                        <TooltipTrigger asChild>
                                            <span className="block truncate text-slate-700 dark:text-slate-300">
                                                {cuota.descripcion || 'Sin descripción'}
                                            </span>
                                        </TooltipTrigger>
                                        <TooltipContent>
                                            <p className="max-w-sm">
                                                {cuota.descripcion || 'Sin descripción'}
                                            </p>
                                        </TooltipContent>
                                    </Tooltip>
                                </TableCell>
                                <TableCell className="text-right font-medium text-slate-900 dark:text-slate-100 tabular-nums">
                                    {formatCurrency(parseFloat(cuota.valor_cuota))}
                                </TableCell>
                                <TableCell className="text-right text-slate-600 dark:text-slate-400 tabular-nums">
                                    {parseFloat(cuota.porcentaje_cuota).toFixed(2)}%
                                </TableCell>
                                <TableCell className="text-slate-700 dark:text-slate-300">
                                    {formatDate(cuota.fecha_pago_programada)}
                                </TableCell>
                                <TableCell className="text-slate-700 dark:text-slate-300">
                                    {cuota.fecha_pago_real
                                        ? formatDate(cuota.fecha_pago_real)
                                        : <span className="text-slate-400 dark:text-slate-500">-</span>}
                                </TableCell>
                                <TableCell>
                                    {getEstadoBadge(cuota.estado as EstadoCuotaOP, cuota.esta_vencida)}
                                </TableCell>
                                <TableCell className="text-right">
                                    {getDiasIndicador(cuota.dias_hasta_pago, cuota.estado as EstadoCuotaOP)}
                                </TableCell>
                                {showActions && (
                                    <TableCell className="text-center">
                                        {cuota.estado === 'PENDIENTE' && onMarcarPagada && (
                                            <Button
                                                size="sm"
                                                variant="outline"
                                                className="text-green-600 dark:text-green-400 hover:text-green-700 dark:hover:text-green-300 hover:bg-green-50 dark:hover:bg-green-950/30"
                                                onClick={() => onMarcarPagada(cuota.id)}
                                            >
                                                <Check className="w-4 h-4" />
                                            </Button>
                                        )}
                                    </TableCell>
                                )}
                            </TableRow>
                        ))}
                    </TableBody>
                    <TableFooter>
                        <TableRow>
                            <TableCell className="text-center">Total</TableCell>
                            <TableCell>
                                {cuotas.length} cuota{cuotas.length !== 1 ? 's' : ''}
                            </TableCell>
                            <TableCell className="text-right text-slate-900 dark:text-slate-100 tabular-nums">
                                {formatCurrency(totalValor)}
                            </TableCell>
                            <TableCell className="text-right text-slate-700 dark:text-slate-300 tabular-nums">
                                {totalPorcentaje.toFixed(2)}%
                            </TableCell>
                            <TableCell colSpan={showActions ? 5 : 4}></TableCell>
                        </TableRow>
                    </TableFooter>
                </Table>
            </TooltipProvider>
        </div>
    )
}

export default TablaCronogramaOP
