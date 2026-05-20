import React, { useState, useRef, useEffect } from 'react'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { useNavigate } from 'react-router-dom'
import { Card, CardHeader, CardTitle, CardContent } from '@/components/ui/card'
import { Button } from '@/components/ui/button'
import {
    Table,
    TableHeader,
    TableRow,
    TableHead,
    TableBody,
    TableCell
} from '@/components/ui/table'
import { useToast } from '@/hooks/use-toast'
import { Loader2, PlusCircle, RefreshCw, Save, X } from 'lucide-react'
import { pacService } from '../services/pac.service'
import { PAC, FUENTES_FINANCIACION_PAC } from '../types/pac.types'
import { formatCurrency } from '@/utils/format'
import { useVigenciaActual } from '../../hooks/useVigenciaActual'

function ProgressBar({ percent }: { percent: number }) {
    const ref = useRef<HTMLDivElement>(null)
    useEffect(() => {
        if (ref.current) ref.current.style.width = `${Math.min(percent, 100)}%`
    }, [percent])
    const color = percent > 90 ? 'bg-red-500' : percent > 70 ? 'bg-amber-500' : 'bg-green-500'
    return <div ref={ref} className={`h-full transition-all duration-500 ${color}`} />
}

export const PACPage = () => {
    const navigate = useNavigate()
    const { vigenciaActual, loading: loadingVigencia } = useVigenciaActual()
    const vigencia = vigenciaActual || 0 // Sin fallback a fecha del sistema
    const { toast } = useToast()
    const queryClient = useQueryClient()
    const [editingId, setEditingId] = useState<number | null>(null)
    const [editValue, setEditValue] = useState<string>('')

    // Query para obtener datos del PAC
    const { data: pacs = [], isLoading, refetch } = useQuery({
        queryKey: ['pacs', vigencia],
        queryFn: () => pacService.getByVigencia(vigencia)
    })

    // Mutación para inicializar vigencia
    const inicializarMutation = useMutation({
        mutationFn: pacService.inicializar,
        onSuccess: (data) => {
            toast({
                title: 'PAC Inicializado',
                description: data.message,
            })
            refetch()
        },
        onError: () => {
            toast({
                title: 'Error',
                description: 'No se pudo inicializar el PAC',
                variant: 'destructive'
            })
        }
    })

    // Mutación para actualizar cupo
    const updateCupoMutation = useMutation({
        mutationFn: ({ id, valor }: { id: number, valor: number }) =>
            pacService.actualizarCupo(id, valor),
        onSuccess: () => {
            toast({ title: 'Cupo actualizado correctamente' })
            setEditingId(null)
            queryClient.invalidateQueries({ queryKey: ['pacs'] })
        },
        onError: () => {
            toast({
                title: 'Error',
                description: 'No se pudo actualizar el cupo',
                variant: 'destructive'
            })
        }
    })

    const handleInicializar = () => {
        inicializarMutation.mutate({ vigencia })
    }

    const handleEdit = (pac: PAC) => {
        setEditingId(pac.id)
        setEditValue(pac.cupo_aprobado.toString())
    }

    const handleSave = (id: number) => {
        const valor = parseFloat(editValue)
        if (isNaN(valor) || valor < 0) {
            toast({ title: 'Valor inválido', variant: 'destructive' })
            return
        }
        updateCupoMutation.mutate({ id, valor })
    }

    // Agrupar datos para la vista matricial
    // Mapa: Fuente -> { mes: PAC }
    const matrixData = React.useMemo(() => {
        const map = new Map<string, Record<number, PAC>>()

        // Inicializar mapa con todas las fuentes
        FUENTES_FINANCIACION_PAC.forEach(fuente => {
            map.set(fuente, {})
        })

        pacs.forEach(pac => {
            const sourceMap = map.get(pac.fuente_financiacion)
            if (sourceMap) {
                sourceMap[pac.mes] = pac
            }
        })

        return map
    }, [pacs])

    if (isLoading || loadingVigencia) {
        return <div className="flex justify-center p-8"><Loader2 className="animate-spin h-8 w-8" /></div>
    }

    return (
        <div className="space-y-6 animate-in fade-in slide-in-from-bottom-4 duration-500">
            <div className="flex justify-between items-center">
                <div>
                    <h1 className="text-3xl font-bold tracking-tight text-slate-900">Programa Anual de Caja (PAC)</h1>
                    <p className="text-slate-500 mt-1">Gestión de cupos mensuales de tesorería - Vigencia {vigencia}</p>
                </div>

                <div className="flex gap-2">
                    {pacs.length === 0 && (
                        <Button onClick={handleInicializar} disabled={inicializarMutation.isPending}>
                            {inicializarMutation.isPending ? <Loader2 className="mr-2 h-4 w-4 animate-spin" /> : <PlusCircle className="mr-2 h-4 w-4" />}
                            Inicializar Vigencia {vigencia}
                        </Button>
                    )}
                    <Button variant="outline" onClick={() => refetch()} size="icon">
                        <RefreshCw className="h-4 w-4" />
                    </Button>
                    <Button
                        variant="outline"
                        size="icon"
                        onClick={() => navigate('/dashboard')}
                        className="hover:bg-red-50 hover:border-red-300"
                        title="Cerrar y volver al dashboard"
                    >
                        <X className="h-4 w-4 text-gray-600" />
                    </Button>
                </div>
            </div>

            {pacs.length === 0 ? (
                <Card className="border-dashed">
                    <CardContent className="flex flex-col items-center justify-center p-12 text-center">
                        <div className="rounded-full bg-slate-100 p-3 mb-4">
                            <RefreshCw className="h-8 w-8 text-slate-400" />
                        </div>
                        <h3 className="font-semibold text-lg text-slate-900">Sin programación para {vigencia}</h3>
                        <p className="text-slate-500 max-w-sm mt-1 mb-4">
                            Aún no se ha definido el PAC para esta vigencia fiscal. Inicialice los registros para comenzar.
                        </p>
                        <Button onClick={handleInicializar}>Inicializar Ahora</Button>
                    </CardContent>
                </Card>
            ) : (
                <Card className="overflow-hidden border-slate-200 dark:border-slate-700 shadow-sm">
                    <CardHeader className="bg-slate-50/50 dark:bg-slate-800/50 border-b border-slate-100 dark:border-slate-700 pb-4">
                        <CardTitle className="text-sm font-medium uppercase tracking-wider text-slate-500 dark:text-slate-400">Matriz de Ejecución Mensual</CardTitle>
                    </CardHeader>
                    <div className="overflow-x-auto">
                        <Table>
                            <TableHeader>
                                <TableRow>
                                    <TableHead className="w-[200px] font-bold text-slate-700 dark:text-slate-300 sticky left-0 bg-slate-50 dark:bg-slate-800 z-10 shadow-[2px_0_5px_-2px_rgba(0,0,0,0.1)]">Fuente de Financiación</TableHead>
                                    {Array.from({ length: 12 }, (_, i) => i + 1).map(mes => (
                                        <TableHead key={mes} className="text-center min-w-[120px] text-xs font-semibold text-slate-600 dark:text-slate-400">
                                            {new Date(0, mes - 1).toLocaleString('es-CO', { month: 'long' }).toUpperCase()}
                                        </TableHead>
                                    ))}
                                </TableRow>
                            </TableHeader>
                            <TableBody>
                                {Array.from(matrixData.entries()).map(([fuente, meses]) => (
                                    <TableRow key={fuente}>
                                        <TableCell className="font-medium text-slate-700 dark:text-slate-300 sticky left-0 bg-white dark:bg-slate-900 z-10 shadow-[2px_0_5px_-2px_rgba(0,0,0,0.05)] border-r border-slate-100 dark:border-slate-700">
                                            {fuente}
                                        </TableCell>
                                        {Array.from({ length: 12 }, (_, i) => i + 1).map(mes => {
                                            const pac = meses[mes]
                                            if (!pac) return <TableCell key={mes} className="bg-slate-50/30" />

                                            const isEditing = editingId === pac.id
                                            const percent = pac.porcentaje_ejecucion || 0

                                            return (
                                                <TableCell key={mes} className="text-right p-2 relative group border-r border-slate-50 last:border-0">
                                                    {isEditing ? (
                                                        <div className="flex items-center gap-1 absolute inset-0 p-1 bg-white z-20 shadow-lg ring-2 ring-primary/20">
                                                            <input
                                                                type="number"
                                                                className="w-full h-full text-xs px-2 focus:outline-none"
                                                                value={editValue}
                                                                onChange={e => setEditValue(e.target.value)}
                                                                autoFocus
                                                                title="Valor del cupo PAC"
                                                                placeholder="Ingrese valor"
                                                                aria-label="Valor del cupo PAC para el mes"
                                                                onKeyDown={e => {
                                                                    if (e.key === 'Enter') handleSave(pac.id)
                                                                    if (e.key === 'Escape') setEditingId(null)
                                                                }}
                                                            />
                                                            <Button size="icon" variant="ghost" className="h-6 w-6 text-green-600 hover:text-green-700 hover:bg-green-50" onClick={() => handleSave(pac.id)}>
                                                                <Save className="h-3 w-3" />
                                                            </Button>
                                                        </div>
                                                    ) : (
                                                        <div
                                                            className="cursor-pointer hover:bg-slate-100 rounded px-2 py-1 transition-all"
                                                            onClick={() => handleEdit(pac)}
                                                        >
                                                            <div className="text-xs font-medium text-slate-700">
                                                                {formatCurrency(pac.cupo_aprobado)}
                                                            </div>
                                                            {/* Barra de progreso visual */}
                                                            <div className="h-1 w-full bg-slate-100 rounded-full mt-1 overflow-hidden">
                                                                <ProgressBar percent={percent} />
                                                            </div>
                                                            <div className="text-[10px] text-slate-400 mt-0.5 opacity-0 group-hover:opacity-100 transition-opacity">
                                                                Disp: {formatCurrency(pac.cupo_disponible)}
                                                            </div>
                                                        </div>
                                                    )}
                                                </TableCell>
                                            )
                                        })}
                                    </TableRow>
                                ))}
                            </TableBody>
                        </Table>
                    </div>
                </Card>
            )}
        </div>
    )
}
