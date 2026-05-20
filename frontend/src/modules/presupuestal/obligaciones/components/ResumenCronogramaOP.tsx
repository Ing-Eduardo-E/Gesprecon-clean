/**
 * Componente: Resumen Estadístico de Cronograma de Pagos de OP
 *
 * Muestra tarjetas con métricas y estadísticas del cronograma heredado,
 * incluyendo totales, valores, y próxima cuota programada.
 */
import React from 'react'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'
import { Badge } from '@/components/ui/badge'
import { Progress } from '@/components/ui/progress'
import { Skeleton } from '@/components/ui/skeleton'
import {
    CalendarCheck,
    DollarSign,
    TrendingUp,
    Clock,
    AlertCircle,
    CheckCircle2,
    Calendar,
    Percent,
} from 'lucide-react'
import { formatCurrency, formatDate } from '@/lib/utils/formatters'
import type { ResumenCronogramaOP as ResumenCronogramaOPData } from '../types/cronograma.types'

interface ResumenCronogramaOPProps {
    resumen?: ResumenCronogramaOPData
    loading?: boolean
}

/**
 * Skeleton de carga para las tarjetas
 */
const CardSkeleton = () => (
    <Card className="transition-colors">
        <CardHeader className="pb-2">
            <Skeleton className="h-4 w-24" />
        </CardHeader>
        <CardContent>
            <Skeleton className="h-8 w-32 mb-2" />
            <Skeleton className="h-3 w-20" />
        </CardContent>
    </Card>
)

export const ResumenCronogramaOP: React.FC<ResumenCronogramaOPProps> = ({
    resumen,
    loading = false,
}) => {
    if (loading) {
        return (
            <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4">
                <CardSkeleton />
                <CardSkeleton />
                <CardSkeleton />
                <CardSkeleton />
            </div>
        )
    }

    if (!resumen) {
        return (
            <div className="bg-pres-bg-inset rounded-lg border p-6 text-center transition-colors">
                <Calendar className="w-10 h-10 text-gray-300 dark:text-gray-600 mx-auto mb-2" />
                <p className="text-pres-text-muted">No hay datos de cronograma disponibles</p>
            </div>
        )
    }

    const porcentajeEjecutado = parseFloat(resumen.porcentaje_ejecutado || '0')
    const valorTotal = parseFloat(resumen.valor_total)
    const valorPagado = parseFloat(resumen.valor_pagado)
    const valorPendiente = parseFloat(resumen.valor_pendiente)
    const valorVencido = parseFloat(resumen.valor_vencido || '0')

    return (
        <div className="space-y-4">
            {/* Fila principal de métricas */}
            <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4">
                {/* Total de Cuotas */}
                <Card className="border-l-4 border-l-blue-500 transition-colors">
                    <CardHeader className="pb-2">
                        <CardTitle className="text-sm font-medium text-pres-text-secondary flex items-center gap-2">
                            <CalendarCheck className="w-4 h-4" />
                            Total Cuotas
                        </CardTitle>
                    </CardHeader>
                    <CardContent>
                        <div className="text-3xl font-bold text-pres-text">
                            {resumen.total_cuotas}
                        </div>
                        <div className="flex gap-2 mt-2 flex-wrap">
                            <Badge variant="outline" className="text-xs">
                                <Clock className="w-3 h-3 mr-1" />
                                {resumen.cuotas_pendientes} pendientes
                            </Badge>
                            <Badge variant="outline" className="text-xs text-green-600 dark:text-green-400">
                                <CheckCircle2 className="w-3 h-3 mr-1" />
                                {resumen.cuotas_pagadas} pagadas
                            </Badge>
                        </div>
                    </CardContent>
                </Card>

                {/* Valor Total */}
                <Card className="border-l-4 border-l-indigo-500 transition-colors">
                    <CardHeader className="pb-2">
                        <CardTitle className="text-sm font-medium text-pres-text-secondary flex items-center gap-2">
                            <DollarSign className="w-4 h-4" />
                            Valor Total
                        </CardTitle>
                    </CardHeader>
                    <CardContent>
                        <div className="text-2xl font-bold text-pres-text">
                            {formatCurrency(valorTotal)}
                        </div>
                        <p className="text-xs text-pres-text-muted mt-1">
                            Cronograma completo heredado
                        </p>
                    </CardContent>
                </Card>

                {/* Valor Pagado */}
                <Card className="border-l-4 border-l-green-500 transition-colors">
                    <CardHeader className="pb-2">
                        <CardTitle className="text-sm font-medium text-pres-text-secondary flex items-center gap-2">
                            <CheckCircle2 className="w-4 h-4" />
                            Valor Pagado
                        </CardTitle>
                    </CardHeader>
                    <CardContent>
                        <div className="text-2xl font-bold text-green-600 dark:text-green-400">
                            {formatCurrency(valorPagado)}
                        </div>
                        <div className="text-xs text-pres-text-muted mt-1">
                            {resumen.cuotas_pagadas} cuota{resumen.cuotas_pagadas !== 1 ? 's' : ''} pagada{resumen.cuotas_pagadas !== 1 ? 's' : ''}
                        </div>
                    </CardContent>
                </Card>

                {/* Próxima Cuota */}
                <Card className="border-l-4 border-l-amber-500 transition-colors">
                    <CardHeader className="pb-2">
                        <CardTitle className="text-sm font-medium text-pres-text-secondary flex items-center gap-2">
                            <Clock className="w-4 h-4" />
                            Próxima Cuota
                        </CardTitle>
                    </CardHeader>
                    <CardContent>
                        {resumen.proxima_cuota_fecha ? (
                            <>
                                <div className="text-lg font-bold text-pres-text">
                                    {formatDate(resumen.proxima_cuota_fecha)}
                                </div>
                                <div className="text-sm text-amber-600 dark:text-amber-400 font-medium mt-1">
                                    {formatCurrency(parseFloat(resumen.proxima_cuota_valor || '0'))}
                                </div>
                                {resumen.proxima_cuota_numero && (
                                    <Badge variant="outline" className="mt-2 text-xs">
                                        Cuota #{resumen.proxima_cuota_numero}
                                    </Badge>
                                )}
                            </>
                        ) : (
                            <div className="text-sm text-pres-text-muted">
                                No hay cuotas pendientes
                            </div>
                        )}
                    </CardContent>
                </Card>
            </div>

            {/* Barra de progreso y métricas adicionales */}
            <div className="grid grid-cols-1 lg:grid-cols-3 gap-4">
                {/* Progreso de ejecución */}
                <Card className="lg:col-span-2 transition-colors">
                    <CardHeader className="pb-2">
                        <CardTitle className="text-sm font-medium text-pres-text-secondary flex items-center gap-2">
                            <TrendingUp className="w-4 h-4" />
                            Progreso de Ejecución
                        </CardTitle>
                    </CardHeader>
                    <CardContent>
                        <div className="space-y-3">
                            <div className="flex justify-between items-center">
                                <span className="text-sm text-pres-text-secondary">
                                    Cuotas ejecutadas
                                </span>
                                <span className="text-lg font-bold text-pres-text">
                                    {porcentajeEjecutado.toFixed(1)}%
                                </span>
                            </div>
                            <Progress
                                value={porcentajeEjecutado}
                                className="h-3"
                            />
                            <div className="flex justify-between text-xs text-pres-text-muted">
                                <span>
                                    Pagado: {formatCurrency(valorPagado)}
                                </span>
                                <span>
                                    Pendiente: {formatCurrency(valorPendiente)}
                                </span>
                            </div>
                        </div>
                    </CardContent>
                </Card>

                {/* Alertas */}
                <Card className="transition-colors">
                    <CardHeader className="pb-2">
                        <CardTitle className="text-sm font-medium text-pres-text-secondary flex items-center gap-2">
                            <AlertCircle className="w-4 h-4" />
                            Alertas
                        </CardTitle>
                    </CardHeader>
                    <CardContent>
                        {resumen.cuotas_vencidas > 0 ? (
                            <div className="bg-red-50 dark:bg-red-950/30 border border-red-200 dark:border-red-800 rounded-lg p-3">
                                <div className="flex items-center gap-2 text-red-700 dark:text-red-400">
                                    <AlertCircle className="w-5 h-5" />
                                    <span className="font-semibold">
                                        {resumen.cuotas_vencidas} cuota{resumen.cuotas_vencidas !== 1 ? 's' : ''} vencida{resumen.cuotas_vencidas !== 1 ? 's' : ''}
                                    </span>
                                </div>
                                <p className="text-sm text-red-600 dark:text-red-400 mt-1">
                                    Valor: {formatCurrency(valorVencido)}
                                </p>
                            </div>
                        ) : (
                            <div className="bg-green-50 dark:bg-green-950/30 border border-green-200 dark:border-green-800 rounded-lg p-3">
                                <div className="flex items-center gap-2 text-green-700 dark:text-green-400">
                                    <CheckCircle2 className="w-5 h-5" />
                                    <span className="font-medium">Sin cuotas vencidas</span>
                                </div>
                                <p className="text-sm text-green-600 dark:text-green-400 mt-1">
                                    El cronograma está al día
                                </p>
                            </div>
                        )}
                    </CardContent>
                </Card>
            </div>

            {/* Resumen detallado */}
            <Card className="transition-colors">
                <CardHeader className="pb-2">
                    <CardTitle className="text-sm font-medium text-pres-text-secondary flex items-center gap-2">
                        <Percent className="w-4 h-4" />
                        Distribución del Cronograma
                    </CardTitle>
                </CardHeader>
                <CardContent>
                    <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
                        <div className="text-center p-3 bg-amber-50 dark:bg-amber-950/30 rounded-lg">
                            <div className="text-lg font-bold text-amber-700 dark:text-amber-400">
                                {resumen.cuotas_pendientes}
                            </div>
                            <div className="text-xs text-amber-600 dark:text-amber-400">Pendientes</div>
                        </div>
                        <div className="text-center p-3 bg-green-50 dark:bg-green-950/30 rounded-lg">
                            <div className="text-lg font-bold text-green-700 dark:text-green-400">
                                {resumen.cuotas_pagadas}
                            </div>
                            <div className="text-xs text-green-600 dark:text-green-400">Pagadas</div>
                        </div>
                        <div className="text-center p-3 bg-red-50 dark:bg-red-950/30 rounded-lg">
                            <div className="text-lg font-bold text-red-700 dark:text-red-400">
                                {resumen.cuotas_vencidas}
                            </div>
                            <div className="text-xs text-red-600 dark:text-red-400">Vencidas</div>
                        </div>
                        <div className="text-center p-3 bg-pres-bg-inset rounded-lg">
                            <div className="text-lg font-bold text-gray-700 dark:text-gray-300">
                                {resumen.cuotas_anuladas || 0}
                            </div>
                            <div className="text-xs text-pres-text-secondary">Anuladas</div>
                        </div>
                    </div>
                </CardContent>
            </Card>
        </div>
    )
}

export default ResumenCronogramaOP
