/**
 * Modal para importación de Pagos Presupuestales desde Excel
 * Sigue el patrón de ImportarOPsModal.tsx
 */
import { useState } from 'react'
import { useQueryClient } from '@tanstack/react-query'
import {
    Dialog,
    DialogContent,
    DialogDescription,
    DialogHeader,
    DialogTitle,
} from '@/components/ui/dialog'
import { Button } from '@/components/ui/button'
import { Card, CardContent } from '@/components/ui/card'
import { Alert, AlertDescription } from '@/components/ui/alert'
import { Badge } from '@/components/ui/badge'
import { Label } from '@/components/ui/label'
import { Switch } from '@/components/ui/switch'
import {
    Download,
    Upload,
    FileSpreadsheet,
    CheckCircle2,
    AlertCircle,
    AlertTriangle,
    Info,
    HelpCircle,
    CreditCard,
    DollarSign,
} from 'lucide-react'
import { toast } from 'sonner'
import { cn } from '@/lib/theme'
import { getWorkflowColors } from '@/lib/module-colors'
import { useImportarPPExcel, useDescargarPlantillaPP } from '../hooks/useImportarPP'
import { ppQueryKeys } from '../hooks/usePagos'

const pagoColors = getWorkflowColors('pago')

interface ImportarPPModalProps {
    isOpen: boolean
    onClose: () => void
    onSuccess?: () => void
    vigenciaFiscal?: number
}

interface ResultadoImportacion {
    importados: number
    errores: { fila: number; error: string }[]
    advertencias: { fila: number; advertencia?: string; mensaje?: string }[]
    total_procesados: number
    pagos_creados: {
        fila: number
        numero_pp: string
        op: string
        valor: number
        estado: string
    }[]
    modo_historico: boolean
}

export function ImportarPPModal({
    isOpen,
    onClose,
    onSuccess,
    vigenciaFiscal,
}: ImportarPPModalProps) {
    const queryClient = useQueryClient()
    const [archivo, setArchivo] = useState<File | null>(null)
    const [modoHistorico, setModoHistorico] = useState(false)
    const [resultado, setResultado] = useState<ResultadoImportacion | null>(null)
    const [mostrarInstrucciones, setMostrarInstrucciones] = useState(true)

    const importarMutation = useImportarPPExcel()
    const descargarPlantillaMutation = useDescargarPlantillaPP()

    // CRÍTICO: nunca usar año del sistema. Si vigenciaFiscal es undefined, el caller tiene un bug.
    const vigencia = vigenciaFiscal || 0

    const handleDescargarPlantilla = () => {
        descargarPlantillaMutation.mutate({ vigenciaFiscal: vigencia })
    }

    const handleSeleccionarArchivo = (e: React.ChangeEvent<HTMLInputElement>) => {
        const file = e.target.files?.[0]
        if (file) {
            if (!file.name.endsWith('.xlsx') && !file.name.endsWith('.xls')) {
                toast.error('Archivo inválido', {
                    description: 'Solo se permiten archivos Excel (.xlsx o .xls)',
                })
                return
            }
            setArchivo(file)
            setResultado(null)
        }
    }

    const handleImportar = async () => {
        if (!archivo) {
            toast.error('Seleccione un archivo')
            return
        }

        const formData = new FormData()
        formData.append('file', archivo)
        formData.append('vigencia_fiscal', vigencia.toString())
        formData.append('modo_historico', modoHistorico.toString())

        importarMutation.mutate(
            { formData },
            {
                onSuccess: (data) => {
                    setResultado(data)

                    if (data.importados > 0) {
                        queryClient.invalidateQueries({ queryKey: ppQueryKeys.lists() })
                        queryClient.invalidateQueries({ queryKey: ppQueryKeys.estadisticas() })
                        onSuccess?.()
                    }
                },
            }
        )
    }

    const handleCerrar = () => {
        setArchivo(null)
        setResultado(null)
        setModoHistorico(false)
        importarMutation.reset()
        onClose()
    }

    const formatCurrency = (amount: number): string => {
        return new Intl.NumberFormat('es-CO', {
            style: 'currency',
            currency: 'COP',
            minimumFractionDigits: 2,
        }).format(amount)
    }

    return (
        <Dialog open={isOpen} onOpenChange={(open) => !open && handleCerrar()}>
            <DialogContent className="max-w-4xl max-h-[90vh] overflow-y-auto bg-pres-bg-card transition-colors">
                <DialogHeader>
                    <DialogTitle className="flex items-center gap-2 text-xl text-pres-text transition-colors">
                        <FileSpreadsheet className={cn('h-6 w-6', pagoColors.icon)} />
                        Importar Pagos Presupuestales
                    </DialogTitle>
                    <DialogDescription>
                        Importar PPs desde archivo Excel para migración de datos históricos
                    </DialogDescription>
                </DialogHeader>

                <div className="space-y-6">
                    {/* Instrucciones colapsables */}
                    <Card
                        className={cn(
                            'border-teal-200 dark:border-teal-700/50 bg-gradient-to-br from-teal-50 to-slate-50 dark:from-teal-900/20 dark:to-slate-900/20',
                            'transition-all duration-300'
                        )}
                    >
                        <CardContent className="p-4">
                            <button
                                onClick={() => setMostrarInstrucciones(!mostrarInstrucciones)}
                                className="flex items-center justify-between w-full"
                            >
                                <div className="flex items-center gap-2">
                                    <HelpCircle className="h-5 w-5 text-teal-600 dark:text-teal-400" />
                                    <span className="font-semibold text-pres-text">
                                        Instrucciones de la Plantilla
                                    </span>
                                </div>
                                <Badge variant="secondary" className="bg-teal-100 dark:bg-teal-900/40 text-teal-700 dark:text-teal-300">
                                    {mostrarInstrucciones ? 'Ocultar' : 'Mostrar'}
                                </Badge>
                            </button>

                            {mostrarInstrucciones && (
                                <div className="mt-4 space-y-4">
                                    {/* Descripción de hojas */}
                                    <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
                                        <div className="flex items-start gap-3 p-3 bg-white rounded-lg border border-slate-200">
                                            <DollarSign className="h-5 w-5 text-teal-600 dark:text-teal-400 flex-shrink-0 mt-0.5" />
                                            <div>
                                                <div className="font-medium text-pres-text text-sm">
                                                    Hoja: OPs_Disponibles
                                                </div>
                                                <div className="text-xs text-pres-text-secondary mt-1">
                                                    <span className="text-teal-700 dark:text-teal-300 font-medium">OPs causadas</span> con saldo disponible para pago.
                                                    Copie el <code className="bg-slate-100 px-1 rounded">op_numero</code>.
                                                </div>
                                            </div>
                                        </div>

                                        <div className="flex items-start gap-3 p-3 bg-white rounded-lg border border-slate-200">
                                            <CreditCard className="h-5 w-5 text-blue-600 flex-shrink-0 mt-0.5" />
                                            <div>
                                                <div className="font-medium text-pres-text text-sm">
                                                    Hoja: Beneficiarios
                                                </div>
                                                <div className="text-xs text-pres-text-secondary mt-1">
                                                    Información bancaria de cada beneficiario para copiar.
                                                </div>
                                            </div>
                                        </div>

                                        <div className="flex items-start gap-3 p-3 bg-white rounded-lg border border-slate-200">
                                            <FileSpreadsheet className="h-5 w-5 text-emerald-600 flex-shrink-0 mt-0.5" />
                                            <div>
                                                <div className="font-medium text-pres-text text-sm">
                                                    Hoja: Importar_Pagos
                                                </div>
                                                <div className="text-xs text-pres-text-secondary mt-1">
                                                    <span className="text-emerald-700 font-medium">Esta es la hoja a diligenciar</span> con los pagos a importar.
                                                </div>
                                            </div>
                                        </div>

                                        <div className="flex items-start gap-3 p-3 bg-white rounded-lg border border-slate-200">
                                            <Info className="h-5 w-5 text-blue-600 flex-shrink-0 mt-0.5" />
                                            <div>
                                                <div className="font-medium text-pres-text text-sm">
                                                    Hoja: Instrucciones
                                                </div>
                                                <div className="text-xs text-pres-text-secondary mt-1">
                                                    Guía detallada de uso con medios de pago válidos.
                                                </div>
                                            </div>
                                        </div>
                                    </div>

                                    {/* Campos */}
                                    <div className="space-y-3">
                                        <h4 className="font-semibold text-pres-text flex items-center gap-2">
                                            <span className="w-3 h-3 bg-blue-600 rounded-full"></span>
                                            Campos Obligatorios (Azul)
                                        </h4>
                                        <div className="grid grid-cols-2 md:grid-cols-4 gap-2 text-sm">
                                            <div className="p-2 bg-blue-50 rounded border border-blue-200">
                                                <code className="font-semibold text-blue-800">op_numero</code>
                                                <div className="text-xs text-blue-700 mt-1">
                                                    Ej: OP-2025-0001
                                                </div>
                                            </div>
                                            <div className="p-2 bg-blue-50 rounded border border-blue-200">
                                                <code className="font-semibold text-blue-800">medio_pago</code>
                                                <div className="text-xs text-blue-700 mt-1">TRANSFERENCIA</div>
                                            </div>
                                            <div className="p-2 bg-blue-50 rounded border border-blue-200">
                                                <code className="font-semibold text-blue-800">valor_pago</code>
                                                <div className="text-xs text-blue-700 mt-1">5000000</div>
                                            </div>
                                            <div className="p-2 bg-blue-50 rounded border border-blue-200">
                                                <code className="font-semibold text-blue-800">
                                                    concepto_pago
                                                </code>
                                                <div className="text-xs text-blue-700 mt-1">Descripción</div>
                                            </div>
                                        </div>

                                        <h4 className="font-semibold text-pres-text flex items-center gap-2 mt-4">
                                            <span className="w-3 h-3 bg-emerald-600 rounded-full"></span>
                                            Campos Opcionales (Verde)
                                        </h4>
                                        <div className="grid grid-cols-2 md:grid-cols-4 gap-2 text-sm">
                                            <div className="p-2 bg-emerald-50 rounded border border-emerald-200">
                                                <code className="font-medium text-emerald-800">banco</code>
                                                <div className="text-xs text-emerald-700">Bancolombia</div>
                                            </div>
                                            <div className="p-2 bg-emerald-50 rounded border border-emerald-200">
                                                <code className="font-medium text-emerald-800">tipo_cuenta</code>
                                                <div className="text-xs text-emerald-700">AHORROS, CORRIENTE</div>
                                            </div>
                                            <div className="p-2 bg-emerald-50 rounded border border-emerald-200">
                                                <code className="font-medium text-emerald-800">
                                                    fecha_expedicion
                                                </code>
                                                <div className="text-xs text-emerald-700">DD-MM-AAAA</div>
                                            </div>
                                            <div className="p-2 bg-emerald-50 rounded border border-emerald-200">
                                                <code className="font-medium text-emerald-800">estado</code>
                                                <div className="text-xs text-emerald-700">ELABORADO, PAGADO</div>
                                            </div>
                                        </div>
                                    </div>

                                    <Alert className="bg-amber-50 border-amber-200">
                                        <AlertTriangle className="h-4 w-4 text-amber-600" />
                                        <AlertDescription className="text-amber-800 text-sm">
                                            <strong>Modo Histórico:</strong> Active esta opción para importar
                                            PPs con estado PAGADO directamente. Útil para migración desde
                                            sistemas anteriores.
                                        </AlertDescription>
                                    </Alert>
                                </div>
                            )}
                        </CardContent>
                    </Card>

                    {/* Acciones */}
                    <div className="flex flex-col md:flex-row gap-4">
                        {/* Descargar plantilla */}
                        <Card className="flex-1 border-slate-200 hover:border-purple-300 transition-colors">
                            <CardContent className="p-4">
                                <div className="flex items-center gap-3 mb-3">
                                    <div className="w-10 h-10 rounded-full bg-teal-100 dark:bg-teal-900/40 flex items-center justify-center">
                                        <Download className="h-5 w-5 text-teal-600 dark:text-teal-400" />
                                    </div>
                                    <div>
                                        <h3 className="font-semibold text-pres-text">
                                            Paso 1: Descargar Plantilla
                                        </h3>
                                        <p className="text-xs text-pres-text-secondary">
                                            Incluye instrucciones y ejemplos
                                        </p>
                                    </div>
                                </div>
                                <Button
                                    onClick={handleDescargarPlantilla}
                                    disabled={descargarPlantillaMutation.isPending}
                                    className="w-full gap-2 bg-gradient-to-r from-teal-500 to-teal-600 text-white"
                                >
                                    {descargarPlantillaMutation.isPending ? (
                                        <>
                                            <div className="animate-spin h-4 w-4 border-2 border-white border-t-transparent rounded-full" />
                                            Descargando...
                                        </>
                                    ) : (
                                        <>
                                            <FileSpreadsheet className="h-4 w-4" />
                                            Descargar plantilla_{vigencia}.xlsx
                                        </>
                                    )}
                                </Button>
                            </CardContent>
                        </Card>

                        {/* Cargar archivo */}
                        <Card className="flex-1 border-slate-200 hover:border-blue-300 transition-colors">
                            <CardContent className="p-4">
                                <div className="flex items-center gap-3 mb-3">
                                    <div className="w-10 h-10 rounded-full bg-blue-100 flex items-center justify-center">
                                        <Upload className="h-5 w-5 text-blue-600" />
                                    </div>
                                    <div>
                                        <h3 className="font-semibold text-pres-text">
                                            Paso 2: Cargar Archivo
                                        </h3>
                                        <p className="text-xs text-pres-text-secondary">
                                            Archivo Excel diligenciado
                                        </p>
                                    </div>
                                </div>
                                <label className="cursor-pointer">
                                    <input
                                        type="file"
                                        accept=".xlsx,.xls"
                                        onChange={handleSeleccionarArchivo}
                                        className="hidden"
                                    />
                                    <div
                                        className={cn(
                                            'w-full py-2 px-4 rounded-md text-center transition-colors',
                                            'border-2 border-dashed',
                                            archivo
                                                ? 'border-blue-400 bg-blue-50 text-blue-700'
                                                : 'border-slate-300 hover:border-blue-400 text-slate-600'
                                        )}
                                    >
                                        {archivo ? (
                                            <span className="flex items-center justify-center gap-2">
                                                <FileSpreadsheet className="h-4 w-4" />
                                                {archivo.name}
                                            </span>
                                        ) : (
                                            'Seleccionar archivo Excel'
                                        )}
                                    </div>
                                </label>
                            </CardContent>
                        </Card>
                    </div>

                    {/* Modo histórico */}
                    <div className="flex items-center justify-between p-4 bg-slate-50 rounded-lg border border-slate-200">
                        <div className="flex items-center gap-3">
                            <div className="w-8 h-8 rounded-full bg-orange-100 flex items-center justify-center">
                                <AlertTriangle className="h-4 w-4 text-orange-600" />
                            </div>
                            <div>
                                <Label htmlFor="modo-historico" className="font-medium text-pres-text">
                                    Modo Histórico (Migración)
                                </Label>
                                <p className="text-xs text-pres-text-secondary">
                                    Permite crear PPs directamente en estado PAGADO
                                </p>
                            </div>
                        </div>
                        <Switch
                            id="modo-historico"
                            checked={modoHistorico}
                            onCheckedChange={setModoHistorico}
                        />
                    </div>

                    {/* Error de importación */}
                    {importarMutation.isError && (
                        <Alert variant="destructive">
                            <AlertCircle className="h-4 w-4" />
                            <AlertDescription>
                                {(importarMutation.error as { response?: { data?: { error?: string } } } | null)?.response?.data?.error ||
                                    importarMutation.error?.message ||
                                    'Error al importar el archivo'}
                            </AlertDescription>
                        </Alert>
                    )}

                    {/* Botón importar */}
                    {archivo && !resultado && (
                        <Button
                            onClick={handleImportar}
                            disabled={importarMutation.isPending}
                            className="w-full gap-2 h-12 text-lg bg-gradient-to-r from-teal-500 to-teal-600 text-white"
                        >
                            {importarMutation.isPending ? (
                                <>
                                    <div className="animate-spin h-5 w-5 border-2 border-white border-t-transparent rounded-full" />
                                    Importando...
                                </>
                            ) : (
                                <>
                                    <Upload className="h-5 w-5" />
                                    Importar Pagos
                                </>
                            )}
                        </Button>
                    )}

                    {/* Resultados */}
                    {resultado && (
                        <div className="space-y-4">
                            <h3 className="font-semibold text-lg flex items-center gap-2">
                                <CheckCircle2 className="h-5 w-5 text-teal-600 dark:text-teal-400" />
                                Resultado de la Importación
                            </h3>

                            <div className="grid grid-cols-3 gap-4">
                                <Card className="border-teal-200 dark:border-teal-700/50 bg-teal-50 dark:bg-teal-900/30">
                                    <CardContent className="p-4 text-center">
                                        <div className="text-2xl font-bold text-teal-600 dark:text-teal-400">
                                            {resultado.importados}
                                        </div>
                                        <div className="text-sm text-teal-600 dark:text-teal-400">Importados</div>
                                    </CardContent>
                                </Card>
                                <Card className="border-amber-200 bg-amber-50">
                                    <CardContent className="p-4 text-center">
                                        <div className="text-2xl font-bold text-amber-700">
                                            {resultado.advertencias?.length || 0}
                                        </div>
                                        <div className="text-sm text-amber-600">Advertencias</div>
                                    </CardContent>
                                </Card>
                                <Card className="border-red-200 bg-red-50">
                                    <CardContent className="p-4 text-center">
                                        <div className="text-2xl font-bold text-red-700">
                                            {resultado.errores?.length || 0}
                                        </div>
                                        <div className="text-sm text-red-600">Errores</div>
                                    </CardContent>
                                </Card>
                            </div>

                            {/* PPs creados */}
                            {resultado.pagos_creados && resultado.pagos_creados.length > 0 && (
                                <Card className="border-teal-200 dark:border-teal-700/50">
                                    <CardContent className="p-4">
                                        <h4 className="font-medium text-pres-text mb-2">PPs Creados:</h4>
                                        <div className="max-h-40 overflow-y-auto space-y-1">
                                            {resultado.pagos_creados.map((pp, idx) => (
                                                <div
                                                    key={idx}
                                                    className="flex items-center justify-between text-sm p-2 bg-teal-50 dark:bg-teal-900/30 rounded"
                                                >
                                                    <span className="font-medium">{pp.numero_pp}</span>
                                                    <span className="text-slate-600">{pp.op}</span>
                                                    <span className="font-medium text-teal-600 dark:text-teal-400">
                                                        {formatCurrency(pp.valor)}
                                                    </span>
                                                    <Badge variant="secondary">{pp.estado}</Badge>
                                                </div>
                                            ))}
                                        </div>
                                    </CardContent>
                                </Card>
                            )}

                            {/* Errores */}
                            {resultado.errores && resultado.errores.length > 0 && (
                                <Alert variant="destructive">
                                    <AlertCircle className="h-4 w-4" />
                                    <AlertDescription>
                                        <div className="font-medium mb-2">Errores encontrados:</div>
                                        <div className="max-h-32 overflow-y-auto text-sm space-y-1">
                                            {resultado.errores.map((err, idx) => (
                                                <div key={idx}>
                                                    <span className="font-medium">Fila {err.fila}:</span>{' '}
                                                    {err.error}
                                                </div>
                                            ))}
                                        </div>
                                    </AlertDescription>
                                </Alert>
                            )}
                        </div>
                    )}

                    {/* Botón cerrar */}
                    <div className="flex justify-end pt-4 border-t">
                        <Button variant="outline" onClick={handleCerrar}>
                            {resultado ? 'Cerrar' : 'Cancelar'}
                        </Button>
                    </div>
                </div>
            </DialogContent>
        </Dialog>
    )
}

export default ImportarPPModal

