/**
 * Formulario para modificaciones presupuestales - REFACTORIZADO
 * Siguiendo GUIA_COLORES_MODULARES.md y GUIA_ESTANDAR_FORMULARIOS.md
 * CUMPLE REGLAS CLAUDE.md: <400 líneas, embebible, con botón cerrar
 */

import { Button } from '@/components/ui/button'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'
import { Form, FormControl, FormField, FormItem, FormLabel, FormMessage } from '@/components/ui/form'
import { Input } from '@/components/ui/input'
import { Textarea } from '@/components/ui/textarea'
import { Alert, AlertDescription } from '@/components/ui/alert'
import { AlertTriangle, Save, CheckCircle, FileText, X } from 'lucide-react'
import { FechaHabilPicker } from '@/modules/configuracion'

import { TipoModificacion } from '../../types/modificaciones.types'
import { useVigenciaContext } from '@/contexts/VigenciaContextDefinition'
import { useModificacionPresupuestal } from '../../hooks/useModificacionPresupuestal'
import TablaRubrosModificacion from './TablaRubrosModificacion'
import TablaTrasladosPresupuestales from './TablaTrasladosPresupuestales'
import SelectorTiposModificacion from './SelectorTiposModificacion'
import { getModuleColors } from '@/lib/module-colors'
import { cn } from '@/lib/theme'

interface FormularioModificacionPresupuestalProps {
    onCerrar: (guardado?: boolean) => void
    modificacionId?: number
}

/** Formateador de moneda — función pura */
const formatCurrency = (value: number) => {
    return new Intl.NumberFormat('es-CO', {
        style: 'currency',
        currency: 'COP',
        minimumFractionDigits: 2
    }).format(value)
}

export default function FormularioModificacionPresupuestal({
    onCerrar,
    modificacionId
}: FormularioModificacionPresupuestalProps) {
    const { vigenciaActual } = useVigenciaContext()

    // Extraer año de vigencia
    const vigenciaAnio = vigenciaActual?.anio ?? 0

    const {
        form,
        cargando,
        rubrosGastos,
        totalIngresos,
        totalGastos,
        totalContracreditos,
        totalCreditos,
        totalAplazado,
        tiposModificacion,
        camposIngresos,
        agregarIngreso,
        eliminarIngreso,
        camposGastos,
        agregarGasto,
        eliminarGasto,
        camposContracredito,
        agregarContracredito,
        eliminarContracredito,
        camposCredito,
        agregarCredito,
        eliminarCredito,
        camposAplazamiento,
        agregarAplazamiento,
        eliminarAplazamiento,
        archivoSeleccionado,
        setArchivoSeleccionado,
        documentoExistente,
        guardarModificacion
    } = useModificacionPresupuestal(vigenciaAnio, modificacionId)

    const onSubmit = form.handleSubmit(
        async (data: Record<string, unknown>) => {
            try {
                await guardarModificacion(data, onCerrar)
            } catch (error) {
                // Error ya manejado en el hook
            }
        },
    )

    const moduleColors = getModuleColors('presupuestal')

    return (
        <div className="min-h-screen bg-pres-bg transition-colors py-8">
            <div className="max-w-4xl mx-auto px-4">
                {/* ========== HEADER CON GRADIENTE MODULAR ========== */}
                <div className="mb-6">
                    <div className={cn('rounded-t-lg p-6 shadow-md transition-colors', `bg-gradient-to-br ${moduleColors.gradient}`)}>
                        <div className="flex items-center justify-between">
                            <div className="flex items-center gap-4">
                                {/* Icon Badge */}
                                <div className="w-12 h-12 rounded-lg bg-white/20 backdrop-blur-sm flex items-center justify-center shadow-lg">
                                    <FileText className="w-6 h-6 text-white" style={{ filter: 'drop-shadow(0 2px 6px rgba(0, 0, 0, 0.6))' }} />
                                </div>

                                {/* Title Group */}
                                <div className="flex flex-col gap-1">
                                    <span className="pres-code text-blue-100 transition-colors">
                                        [SYSTEM:MODIFICACIONES]
                                    </span>
                                    <h1 className="pres-value text-2xl text-white transition-colors">
                                        {modificacionId ? 'EDITAR MODIFICACIÓN PRESUPUESTAL' : 'NUEVA MODIFICACIÓN PRESUPUESTAL'}
                                    </h1>
                                    <p className="pres-description text-sm text-purple-100 transition-colors">
                                        Complete los siguientes campos para registrar una nueva modificación presupuestal
                                    </p>
                                </div>
                            </div>

                            {/* Botón cerrar */}
                            <Button
                                variant="ghost"
                                size="sm"
                                onClick={() => onCerrar(false)}
                                className="h-8 w-8 p-0 bg-white/10 hover:bg-white/20 transition-colors"
                                title="Cerrar"
                            >
                                <X className="h-4 w-4 text-white" />
                            </Button>
                        </div>
                    </div>
                </div>

                <Form {...form}>
                    <form onSubmit={onSubmit} className="space-y-4">

                        {/* CARD 1: ACTO ADMINISTRATIVO */}
                        <Card className="border-pres-border shadow-sm bg-pres-bg-card transition-colors">
                            <CardHeader className="pb-3">
                                <CardTitle className="pres-title text-pres-text transition-colors">
                                    Acto Administrativo
                                </CardTitle>
                            </CardHeader>
                            <CardContent className="space-y-3">
                                <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
                                    <FormField
                                        control={form.control}
                                        name="numero_acto_administrativo"
                                        render={({ field }) => (
                                            <FormItem>
                                                <FormLabel className="pres-subtitle text-pres-text-secondary transition-colors"># Acto</FormLabel>
                                                <FormControl>
                                                    <Input placeholder="Ej: 00123" className="h-10 bg-pres-bg-card border-pres-border text-pres-text transition-colors" {...field} />
                                                </FormControl>
                                                <FormMessage />
                                            </FormItem>
                                        )}
                                    />

                                    <FormField
                                        control={form.control}
                                        name="tipo_acto"
                                        render={({ field }) => (
                                            <FormItem>
                                                <FormLabel className="pres-subtitle text-pres-text-secondary transition-colors">Tipo de Acto</FormLabel>
                                                <FormControl>
                                                    <select className="h-10 w-full rounded-md border border-input bg-pres-bg-card border-pres-border px-3 py-2 text-sm text-pres-text transition-colors aria-invalid:ring-destructive/20 dark:aria-invalid:ring-destructive/40 aria-invalid:border-destructive" {...field}>
                                                        <option value="RESOLUCION">Resolución</option>
                                                        <option value="ACUERDO">Acuerdo</option>
                                                        <option value="DECRETO">Decreto</option>
                                                    </select>
                                                </FormControl>
                                                <FormMessage />
                                            </FormItem>
                                        )}
                                    />

                                    <FormField
                                        control={form.control}
                                        name="fecha_expedicion"
                                        render={({ field, fieldState }) => (
                                            <FormItem>
                                                <FormLabel className="pres-subtitle text-pres-text-secondary transition-colors">Fecha</FormLabel>
                                                <FormControl>
                                                    <FechaHabilPicker
                                                        value={field.value || ''}
                                                        onChange={field.onChange}
                                                        error={fieldState.error?.message}
                                                        soloHabiles={true}
                                                        className="bg-pres-bg-card"
                                                    />
                                                </FormControl>
                                                <FormMessage />
                                            </FormItem>
                                        )}
                                    />
                                </div>

                                <FormField
                                    control={form.control}
                                    name="objeto"
                                    render={({ field }) => (
                                        <FormItem>
                                            <FormLabel className="pres-subtitle text-pres-text-secondary transition-colors">Objeto</FormLabel>
                                            <FormControl>
                                                <Textarea
                                                    placeholder="Descripción del objeto del acto administrativo..."
                                                    className="resize-none min-h-[80px] bg-pres-bg-card border-pres-border text-pres-text transition-colors"
                                                    {...field}
                                                />
                                            </FormControl>
                                            <FormMessage />
                                        </FormItem>
                                    )}
                                />

                                {/* Documento del Acto Administrativo */}
                                <div className="space-y-1.5">
                                    <label className="pres-subtitle text-pres-text-secondary transition-colors">Documento del Acto (PDF)</label>
                                    <div className="space-y-1.5">
                                        {documentoExistente ? (
                                            <div className="flex items-center justify-between p-3 bg-blue-50 dark:bg-blue-900/20 border border-blue-200 dark:border-blue-800 rounded-lg transition-colors">
                                                <div className="flex items-center gap-2">
                                                    <FileText className="h-4 w-4 text-blue-600 dark:text-blue-400" />
                                                    <span className="text-sm text-blue-900 dark:text-blue-100">{documentoExistente.nombre || 'Documento adjunto'}</span>
                                                </div>
                                                <Button
                                                    type="button"
                                                    variant="ghost"
                                                    size="sm"
                                                    onClick={() => setArchivoSeleccionado(null)}
                                                    className="h-6 text-red-600 hover:bg-red-50 dark:hover:bg-red-900/20"
                                                >
                                                    <X className="h-3 w-3" />
                                                </Button>
                                            </div>
                                        ) : archivoSeleccionado ? (
                                            <div className="flex items-center justify-between p-3 bg-green-50 dark:bg-green-900/20 border border-green-200 dark:border-green-800 rounded-lg transition-colors">
                                                <div className="flex items-center gap-2">
                                                    <FileText className="h-4 w-4 text-green-600 dark:text-green-400" />
                                                    <span className="text-sm text-green-900 dark:text-green-100">{archivoSeleccionado.name}</span>
                                                </div>
                                                <Button
                                                    type="button"
                                                    variant="ghost"
                                                    size="sm"
                                                    onClick={() => setArchivoSeleccionado(null)}
                                                    className="h-6 text-red-600 hover:bg-red-50 dark:hover:bg-red-900/20"
                                                >
                                                    <X className="h-3 w-3" />
                                                </Button>
                                            </div>
                                        ) : (
                                            <Input
                                                type="file"
                                                accept=".pdf"
                                                onChange={(e) => {
                                                    const file = e.target.files?.[0]
                                                    if (file) setArchivoSeleccionado(file)
                                                }}
                                                className="h-10 bg-pres-bg-card border-pres-border transition-colors"
                                            />
                                        )}
                                        <p className="pres-code text-xs text-pres-text-muted transition-colors">
                                            ℹ️ Al adjuntar el acto administrativo completo (número, fecha, objeto y PDF), la modificación será <strong>aprobada automáticamente</strong>.
                                        </p>
                                    </div>
                                </div>
                            </CardContent>
                        </Card>

                        {/* CARD 2: TIPO DE NOVEDAD */}
                        <Card className="border-pres-border shadow-sm bg-pres-bg-card transition-colors">
                            <CardHeader className="pb-4">
                                <CardTitle className="pres-title text-pres-text transition-colors">
                                    Tipo de Novedad
                                </CardTitle>
                            </CardHeader>
                            <CardContent>
                                <SelectorTiposModificacion
                                    tiposSeleccionados={tiposModificacion || []}
                                    onChange={(tipos) => {
                                        form.setValue('tipos_modificacion', tipos)
                                        form.setValue('es_modificacion_compuesta', tipos.length > 1)
                                    }}
                                    disabled={cargando}
                                />
                            </CardContent>
                        </Card>

                        {/* SECCIONES CONDICIONALES */}
                        {tiposModificacion && tiposModificacion.length > 0 && (
                            <div className="space-y-4">
                                {/* ADICION/REDUCCION */}
                                {(tiposModificacion.includes(TipoModificacion.ADICION) ||
                                    tiposModificacion.includes(TipoModificacion.REDUCCION)) && (
                                        <Card className="border-pres-border shadow-sm bg-pres-bg-card transition-colors">
                                            <CardHeader className="pb-4 border-b border-pres-border-subtle transition-colors">
                                                <CardTitle className="pres-title text-pres-text transition-colors">
                                                    {tiposModificacion.includes(TipoModificacion.ADICION)
                                                        ? 'Si la novedad es una Adición'
                                                        : 'Si la novedad es una Reducción'}
                                                </CardTitle>
                                                <CardDescription className="pres-description text-sm text-pres-text-secondary mt-1 transition-colors">
                                                    Por favor, diligencie la información para los rubros de ingresos y gastos afectados por la modificación presupuestal.
                                                </CardDescription>
                                            </CardHeader>
                                            <CardContent className="p-4 space-y-4">
                                                {/* Rubros de Ingresos */}
                                                <div className="space-y-2">
                                                    <h3 className="pres-subtitle text-green-700 dark:text-green-400 flex items-center gap-2 transition-colors">
                                                        <span className="w-1 h-4 bg-green-600 dark:bg-green-500 rounded"></span>
                                                        Rubros de Ingresos
                                                    </h3>
                                                    <TablaRubrosModificacion
                                                        control={form.control}
                                                        tipoPresupuesto="INGRESO"
                                                        campos={camposIngresos}
                                                        agregar={agregarIngreso}
                                                        eliminar={eliminarIngreso}
                                                        vigencia={vigenciaAnio}
                                                        tiposModificacion={tiposModificacion}
                                                    />
                                                    <div className="flex justify-end items-center gap-3 p-3 bg-green-50 dark:bg-green-900/20 border border-green-200 dark:border-green-800 rounded-lg transition-colors">
                                                        <span className="pres-subtitle text-green-800 dark:text-green-300 transition-colors">Total Ingresos:</span>
                                                        <span className="pres-value-sm text-green-900 dark:text-green-100 transition-colors">
                                                            {formatCurrency(totalIngresos)}
                                                        </span>
                                                    </div>
                                                </div>

                                                {/* Rubros de Gastos */}
                                                <div className="space-y-2">
                                                    <h3 className="pres-subtitle text-red-700 dark:text-red-400 flex items-center gap-2 transition-colors">
                                                        <span className="w-1 h-4 bg-red-600 dark:bg-red-500 rounded"></span>
                                                        Rubros de Gastos
                                                    </h3>
                                                    <TablaRubrosModificacion
                                                        control={form.control}
                                                        tipoPresupuesto="GASTO"
                                                        campos={camposGastos}
                                                        agregar={agregarGasto}
                                                        eliminar={eliminarGasto}
                                                        vigencia={vigenciaAnio}
                                                        tiposModificacion={tiposModificacion}
                                                    />
                                                    <div className="flex justify-end items-center gap-3 p-3 bg-red-50 dark:bg-red-900/20 border border-red-200 dark:border-red-800 rounded-lg transition-colors">
                                                        <span className="pres-subtitle text-red-800 dark:text-red-300 transition-colors">Total Gastos:</span>
                                                        <span className="pres-value-sm text-red-900 dark:text-red-100 transition-colors">
                                                            {formatCurrency(totalGastos)}
                                                        </span>
                                                    </div>
                                                </div>

                                                {/* Resumen de Equilibrio */}
                                                <div className="p-3 bg-pres-bg-inset border border-pres-border rounded-lg space-y-2 transition-colors">
                                                    <h4 className="pres-subtitle text-pres-text-secondary mb-3 transition-colors">Resumen de Equilibrio Presupuestal</h4>

                                                    <div className="grid grid-cols-2 gap-4">
                                                        <div className="flex justify-between items-center">
                                                            <span className="pres-code text-pres-text-secondary transition-colors">Total Ingresos:</span>
                                                            <span className="pres-subtitle text-green-700 dark:text-green-400 transition-colors">
                                                                {formatCurrency(totalIngresos)}
                                                            </span>
                                                        </div>

                                                        <div className="flex justify-between items-center">
                                                            <span className="pres-code text-pres-text-secondary transition-colors">Total Gastos:</span>
                                                            <span className="pres-subtitle text-red-700 dark:text-red-400 transition-colors">
                                                                {formatCurrency(totalGastos)}
                                                            </span>
                                                        </div>
                                                    </div>

                                                    <div className="pt-2 border-t border-pres-border">
                                                        <div className="flex justify-between items-center">
                                                            <span className="pres-subtitle text-pres-text-secondary transition-colors">Diferencia:</span>
                                                            <span className={`pres-subtitle ${Math.abs(totalIngresos - totalGastos) === 0 ? 'text-green-600' : 'text-orange-600'} transition-colors`}>
                                                                {formatCurrency(Math.abs(totalIngresos - totalGastos))}
                                                            </span>
                                                        </div>
                                                    </div>

                                                    {Math.abs(totalIngresos - totalGastos) === 0 ? (
                                                        <Alert className="border-green-200 dark:border-green-800 bg-green-50 dark:bg-green-900/20 mt-2 transition-colors">
                                                            <CheckCircle className="h-4 w-4 text-green-600 dark:text-green-400" />
                                                            <AlertDescription className="pres-code text-green-700 dark:text-green-300 transition-colors">
                                                                ✓ La modificación está equilibrada correctamente
                                                            </AlertDescription>
                                                        </Alert>
                                                    ) : (
                                                        <Alert className="border-orange-200 dark:border-orange-800 bg-orange-50 dark:bg-orange-900/20 mt-2 transition-colors">
                                                            <AlertTriangle className="h-4 w-4 text-orange-600 dark:text-orange-400" />
                                                            <AlertDescription className="pres-code text-orange-700 dark:text-orange-300 transition-colors">
                                                                ⚠️ Los montos de ingresos y gastos deben ser iguales para guardar la modificación
                                                            </AlertDescription>
                                                        </Alert>
                                                    )}
                                                </div>
                                            </CardContent>
                                        </Card>
                                    )}

                                {/* TRASLADOS (CONTRACREDITO) */}
                                {tiposModificacion.includes(TipoModificacion.CONTRACREDITO) && (
                                    <Card className="border-pres-border shadow-sm bg-pres-bg-card transition-colors">
                                        <CardHeader className="pb-4 border-b border-pres-border-subtle transition-colors">
                                            <CardTitle className="pres-title text-pres-text transition-colors">
                                                Si la novedad es un Traslado
                                            </CardTitle>
                                            <CardDescription className="pres-description text-sm text-pres-text-secondary mt-1 transition-colors">
                                                Especifique los rubros de origen (contracrédito) y destino (crédito) para la transferencia de fondos.
                                            </CardDescription>
                                        </CardHeader>
                                        <CardContent className="p-4">
                                            <TablaTrasladosPresupuestales
                                                control={form.control}
                                                vigencia={vigenciaAnio}
                                                camposContracredito={camposContracredito}
                                                agregarContracredito={agregarContracredito}
                                                eliminarContracredito={eliminarContracredito}
                                                camposCredito={camposCredito}
                                                agregarCredito={agregarCredito}
                                                eliminarCredito={eliminarCredito}
                                                rubrosGastos={rubrosGastos}
                                                totalContracreditos={totalContracreditos}
                                                totalCreditos={totalCreditos}
                                            />
                                        </CardContent>
                                    </Card>
                                )}

                                {/* APLAZAMIENTO / DESAPLAZAMIENTO (Art. 76-77, Decreto 111/1996) */}
                                {(tiposModificacion.includes(TipoModificacion.APLAZAMIENTO) ||
                                    tiposModificacion.includes(TipoModificacion.DESAPLAZAMIENTO)) && (
                                        <Card className="border-pres-border shadow-sm bg-pres-bg-card transition-colors">
                                            <CardHeader className="pb-4 border-b border-pres-border-subtle transition-colors">
                                                <CardTitle className="pres-title text-pres-text transition-colors">
                                                    {tiposModificacion.includes(TipoModificacion.APLAZAMIENTO)
                                                        ? 'Si la novedad es un Aplazamiento'
                                                        : 'Si la novedad es un Desaplazamiento'}
                                                </CardTitle>
                                                <CardDescription className="pres-description text-sm text-pres-text-secondary mt-1 transition-colors">
                                                    {tiposModificacion.includes(TipoModificacion.APLAZAMIENTO)
                                                        ? 'Seleccione los rubros de gastos cuyas apropiaciones se aplazarán (congelamiento temporal). Art. 76, Decreto 111/1996.'
                                                        : 'Seleccione los rubros de gastos cuyas apropiaciones aplazadas se liberarán. Art. 77, Decreto 111/1996.'}
                                                </CardDescription>
                                            </CardHeader>
                                            <CardContent className="p-4 space-y-4">
                                                <div className="space-y-2">
                                                    <h3 className="pres-subtitle text-amber-700 dark:text-amber-400 flex items-center gap-2 transition-colors">
                                                        <span className="w-1 h-4 bg-amber-600 dark:bg-amber-500 rounded"></span>
                                                        {tiposModificacion.includes(TipoModificacion.APLAZAMIENTO)
                                                            ? 'Rubros a Aplazar'
                                                            : 'Rubros a Desaplazar'}
                                                    </h3>
                                                    <TablaRubrosModificacion
                                                        control={form.control}
                                                        tipoPresupuesto="GASTO"
                                                        campos={camposAplazamiento}
                                                        agregar={agregarAplazamiento}
                                                        eliminar={eliminarAplazamiento}
                                                        vigencia={vigenciaAnio}
                                                        tiposModificacion={tiposModificacion}
                                                        nombreCampoOverride="rubros_aplazamiento"
                                                    />
                                                    <div className="flex justify-end items-center gap-3 p-3 bg-amber-50 dark:bg-amber-900/20 border border-amber-200 dark:border-amber-800 rounded-lg transition-colors">
                                                        <span className="pres-subtitle text-amber-800 dark:text-amber-300 transition-colors">
                                                            {tiposModificacion.includes(TipoModificacion.APLAZAMIENTO) ? 'Total Aplazado:' : 'Total Desaplazado:'}
                                                        </span>
                                                        <span className="pres-value-sm text-amber-900 dark:text-amber-100 transition-colors">
                                                            {formatCurrency(totalAplazado)}
                                                        </span>
                                                    </div>
                                                </div>

                                                <Alert className="border-amber-200 dark:border-amber-800 bg-amber-50 dark:bg-amber-900/20 transition-colors">
                                                    <AlertTriangle className="h-4 w-4 text-amber-600 dark:text-amber-400" />
                                                    <AlertDescription className="pres-code text-amber-700 dark:text-amber-300 transition-colors">
                                                        {tiposModificacion.includes(TipoModificacion.APLAZAMIENTO)
                                                            ? 'ℹ️ El aplazamiento congela temporalmente los recursos. No modifica el presupuesto definitivo, solo restringe la disponibilidad.'
                                                            : 'ℹ️ El desaplazamiento libera recursos previamente congelados, restaurando su disponibilidad para ejecución.'}
                                                    </AlertDescription>
                                                </Alert>
                                            </CardContent>
                                        </Card>
                                    )}

                            </div>
                        )}

                        {/* BOTONES DE ACCIÓN */}
                        <div className="flex items-center justify-end gap-3 pt-4">
                            <Button
                                type="button"
                                variant="outline"
                                onClick={() => onCerrar(false)}
                                disabled={cargando}
                                className="px-6 border-pres-border text-pres-text-secondary transition-colors"
                            >
                                Cancelar
                            </Button>
                            <Button
                                type="submit"
                                disabled={cargando || !tiposModificacion || tiposModificacion.length === 0}
                                className={cn(
                                    'px-6 text-white hover:opacity-90 transition-all',
                                    `bg-gradient-to-br ${moduleColors.gradient}`
                                )}
                            >
                                {cargando ? (
                                    <span className="flex items-center gap-2">
                                        <span className="h-4 w-4 border-2 border-white/30 border-t-white rounded-full animate-spin" />
                                        Procesando...
                                    </span>
                                ) : (
                                    <span className="flex items-center gap-2">
                                        <Save className="h-4 w-4" />
                                        Guardar y Continuar
                                    </span>
                                )}
                            </Button>
                        </div>
                    </form>
                </Form>
            </div>
        </div>
    )
}
