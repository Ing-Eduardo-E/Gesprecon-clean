/**
 * Página de Homologación Contable
 * Permite vincular rubros presupuestales con cuentas del Plan Único de Cuentas (PUC)
 */

import React, { useState, useEffect, useCallback } from 'react'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'
import { Button } from '@/components/ui/button'
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from '@/components/ui/table'
import { Badge } from '@/components/ui/badge'
import { Alert, AlertDescription } from '@/components/ui/alert'
import { toast } from 'sonner'
import { Loader2, Save, RefreshCcw, AlertCircle, Info } from 'lucide-react'
import { Tooltip, TooltipContent, TooltipProvider, TooltipTrigger } from '@/components/ui/tooltip'
import LayoutContabilidad from '../components/LayoutContabilidad'
import { SelectorCuentaContable } from '../components/SelectorCuentaContable'
import rubrosService from '@/modules/presupuestal/presupuesto/services/rubrosService'
import { useVigenciaContext } from '@/contexts/VigenciaContextDefinition'
import type { RubroPresupuestal, TipoPresupuesto } from '@/modules/presupuestal/shared/types/presupuestal.types'
import { logger } from '@/utils/logger'

const HomologacionContablePage: React.FC = () => {
    const { vigenciaActual } = useVigenciaContext()
    const anio = vigenciaActual?.anio ?? new Date().getFullYear()
    const [tipoPresupuesto, setTipoPresupuesto] = useState<TipoPresupuesto>('GASTO')
    const [rubros, setRubros] = useState<RubroPresupuestal[]>([])
    const [loading, setLoading] = useState(false)
    const [saving, setSaving] = useState(false)
    const [cambios, setCambios] = useState<Record<string, Partial<RubroPresupuestal>>>({})

    const cargarRubros = useCallback(async () => {
        setLoading(true)
        try {
            const data = await rubrosService.obtenerRubros(tipoPresupuesto, anio)
            // Filtrar solo cuentas finales (tipo 'C') para homologación activa
            setRubros(data.filter(r => r.tipo === 'C'))
            setCambios({})
        } catch (error) {
            logger.error('Error al cargar rubros:', error)
            toast.error('Error al cargar rubros presupuestales')
        } finally {
            setLoading(false)
        }
    }, [tipoPresupuesto, anio])

    useEffect(() => {
        cargarRubros()
    }, [cargarRubros])

    const handleMapeoChange = (rubroId: string, campo: 'contabilidad_1' | 'contabilidad_2' | 'contraloria', valor: string) => {
        setCambios(prev => ({
            ...prev,
            [rubroId]: {
                ...prev[rubroId],
                [campo]: valor
            }
        }))
    }

    const handleGuardar = async () => {
        const mapeos = Object.entries(cambios).map(([id, values]) => ({
            rubro_id: parseInt(id),
            contabilidad_1: values.contabilidad_1 ?? undefined,
            contabilidad_2: values.contabilidad_2 ?? undefined,
            contraloria: values.contraloria ?? undefined
        }))

        if (mapeos.length === 0) {
            toast.info('No hay cambios pendientes por guardar')
            return
        }

        setSaving(true)
        try {
            const response = await rubrosService.homologarLote(mapeos)
            if (response.success) {
                toast.success(response.message)
                cargarRubros()
            } else {
                toast.error('Ocurrieron errores al guardar la homologación')
            }
        } catch (error) {
            logger.error('Error al guardar:', error)
            toast.error('Error de red al intentar guardar los cambios')
        } finally {
            setSaving(false)
        }
    }

    const numCambios = Object.keys(cambios).length

    return (
        <LayoutContabilidad
            title="Homologación Presupuestal-Contable"
            subtitle="Defina las cuentas contables asociadas a cada rubro para la generación automática de asientos"
        >
            <div className="space-y-6">
                <Card className="border-t-4 border-t-blue-600">
                    <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-4 border-b">
                        <div>
                            <CardTitle className="text-xl font-bold">Mapeo de Cuentas</CardTitle>
                            <div className="flex gap-2 mt-1">
                                <Badge variant="outline" className="bg-blue-50 text-blue-700">Vigencia {anio}</Badge>
                                {numCambios > 0 && (
                                    <Badge variant="secondary" className="bg-orange-100 text-orange-700 animate-pulse">
                                        {numCambios} cambios pendientes
                                    </Badge>
                                )}
                            </div>
                        </div>

                        <div className="flex items-center space-x-3">
                            <div className="bg-muted p-1 rounded-lg flex gap-1">
                                <Button
                                    variant={tipoPresupuesto === 'INGRESO' ? 'secondary' : 'ghost'}
                                    size="sm"
                                    onClick={() => setTipoPresupuesto('INGRESO')}
                                    className="px-4"
                                >
                                    Ingresos
                                </Button>
                                <Button
                                    variant={tipoPresupuesto === 'GASTO' ? 'secondary' : 'ghost'}
                                    size="sm"
                                    onClick={() => setTipoPresupuesto('GASTO')}
                                    className="px-4"
                                >
                                    Gastos
                                </Button>
                            </div>

                            <TooltipProvider>
                                <Tooltip>
                                    <TooltipTrigger asChild>
                                        <Button variant="outline" size="icon" onClick={cargarRubros} disabled={loading}>
                                            <RefreshCcw className={`h-4 w-4 ${loading ? 'animate-spin' : ''}`} />
                                        </Button>
                                    </TooltipTrigger>
                                    <TooltipContent>Refrescar datos</TooltipContent>
                                </Tooltip>
                            </TooltipProvider>

                            <Button
                                onClick={handleGuardar}
                                className="bg-blue-600 hover:bg-blue-700"
                                disabled={saving || numCambios === 0}
                            >
                                {saving ? <Loader2 className="mr-2 h-4 w-4 animate-spin" /> : <Save className="mr-2 h-4 w-4" />}
                                Guardar Homologaciones
                            </Button>
                        </div>
                    </CardHeader>
                    <CardContent className="pt-6">
                        {loading ? (
                            <div className="flex flex-col items-center justify-center py-24 gap-4">
                                <Loader2 className="h-10 w-10 animate-spin text-blue-600" />
                                <p className="text-muted-foreground font-medium">Cargando catálogo presupuestal...</p>
                            </div>
                        ) : rubros.length === 0 ? (
                            <div className="flex flex-col items-center justify-center py-24 text-center border-2 border-dashed rounded-xl">
                                <AlertCircle className="h-12 w-12 text-muted-foreground mb-4 opacity-30" />
                                <h3 className="text-lg font-semibold">Sin rubros disponibles</h3>
                                <p className="max-w-md text-muted-foreground mt-2">
                                    No se encontraron rubros finales de tipo {tipoPresupuesto} para la vigencia actual.
                                    Asegúrese de haber cargado el presupuesto inicial.
                                </p>
                                <Button variant="outline" className="mt-6" onClick={cargarRubros}> Reintentar </Button>
                            </div>
                        ) : (
                            <div className="rounded-lg border shadow-sm overflow-hidden">
                                <Table>
                                    <TableHeader className="bg-gray-50/50">
                                        <TableRow>
                                            <TableHead className="w-[180px] font-bold">Código Rubro</TableHead>
                                            <TableHead className="font-bold">Nombre del Rubro</TableHead>
                                            <TableHead className="w-[300px] font-bold">
                                                <div className="flex items-center gap-2">
                                                    {tipoPresupuesto === 'INGRESO' ? 'Cuenta Activo (CxC)' : 'Cuenta Gasto (Egresos)'}
                                                    <TooltipProvider>
                                                        <Tooltip>
                                                            <TooltipTrigger><Info className="h-3.5 w-3.5 text-muted-foreground" /></TooltipTrigger>
                                                            <TooltipContent>
                                                                {tipoPresupuesto === 'INGRESO' ? 'Cuenta clase 13' : 'Cuenta clase 5 o 6'}
                                                            </TooltipContent>
                                                        </Tooltip>
                                                    </TooltipProvider>
                                                </div>
                                            </TableHead>
                                            <TableHead className="w-[300px] font-bold">
                                                <div className="flex items-center gap-2">
                                                    {tipoPresupuesto === 'INGRESO' ? 'Cuenta Ingreso' : 'Cuenta Pasivo (CxP)'}
                                                    <TooltipProvider>
                                                        <Tooltip>
                                                            <TooltipTrigger><Info className="h-3.5 w-3.5 text-muted-foreground" /></TooltipTrigger>
                                                            <TooltipContent>
                                                                {tipoPresupuesto === 'INGRESO' ? 'Cuenta clase 4' : 'Cuenta clase 2'}
                                                            </TooltipContent>
                                                        </Tooltip>
                                                    </TooltipProvider>
                                                </div>
                                            </TableHead>
                                            <TableHead className="w-[120px] font-bold">CGR (SUI)</TableHead>
                                        </TableRow>
                                    </TableHeader>
                                    <TableBody>
                                        {rubros.map((rubro) => (
                                            <TableRow key={rubro.id}>
                                                <TableCell className="font-mono text-xs font-bold text-blue-700 dark:text-blue-400 bg-slate-50/20 dark:bg-slate-800/30">
                                                    {rubro.codigo_completo}
                                                </TableCell>
                                                <TableCell className="max-w-[280px]">
                                                    <p className="text-sm font-medium line-clamp-2" title={rubro.nombre_cuenta}>
                                                        {rubro.nombre_cuenta}
                                                    </p>
                                                </TableCell>
                                                <TableCell>
                                                    <SelectorCuentaContable
                                                        value={(cambios[rubro.id]?.contabilidad_1 as string) ?? rubro.contabilidad_1 ?? ''}
                                                        onChange={(cuenta) => handleMapeoChange(rubro.id, 'contabilidad_1', cuenta?.codigo || '')}
                                                    />
                                                </TableCell>
                                                <TableCell>
                                                    <SelectorCuentaContable
                                                        value={(cambios[rubro.id]?.contabilidad_2 as string) ?? rubro.contabilidad_2 ?? ''}
                                                        onChange={(cuenta) => handleMapeoChange(rubro.id, 'contabilidad_2', cuenta?.codigo || '')}
                                                    />
                                                </TableCell>
                                                <TableCell>
                                                    <input
                                                        type="text"
                                                        placeholder="Cód. SUI"
                                                        className="flex h-10 w-full rounded-md border border-input bg-transparent px-3 py-2 text-sm ring-offset-background file:border-0 file:bg-transparent file:text-sm file:font-medium placeholder:text-muted-foreground focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring focus-visible:ring-offset-2 disabled:cursor-not-allowed disabled:opacity-50"
                                                        value={(cambios[rubro.id]?.contraloria as string) ?? rubro.contraloria ?? ''}
                                                        onChange={(e) => handleMapeoChange(rubro.id, 'contraloria', e.target.value)}
                                                        maxLength={15}
                                                    />
                                                </TableCell>
                                            </TableRow>
                                        ))}
                                    </TableBody>
                                </Table>
                            </div>
                        )}
                    </CardContent>
                </Card>

                <Alert className="bg-amber-50 border-amber-200 text-amber-800">
                    <Info className="h-4 w-4" />
                    <AlertDescription className="text-sm">
                        <b>Nota:</b> Estos mapeos son fundamentales para que el sistema genere automáticamente los asientos contables
                        durante la causación de facturas, pagos y recaudos. Sin ellos, el presupuesto no fluirá a la contabilidad.
                    </AlertDescription>
                </Alert>
            </div>
        </LayoutContabilidad>
    )
}

export default HomologacionContablePage
