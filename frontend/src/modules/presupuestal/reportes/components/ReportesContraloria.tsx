/**
 * Componente: Reportes de Contraloría
 * 
 * Página principal para exportar los formatos CSV requeridos por la Contraloría
 * para la Rendición de Cuentas (SIA - Sistema Integral de Auditoría)
 */
import { useState } from 'react'
import { Card, CardContent, CardHeader, CardTitle, CardDescription } from '@/components/ui/card'
import { Button } from '@/components/ui/button'
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select'
import { Badge } from '@/components/ui/badge'
import {
    Download,
    FileSpreadsheet,
    Shield,
    Calendar,
    TrendingUp,
    TrendingDown,
    FileCheck,
    RefreshCw,
    Info
} from 'lucide-react'
import { cn } from '@/lib/utils'
import { useVigenciaContext } from '@/contexts/VigenciaContextDefinition'
import { toast } from 'sonner'
import api from '@/services/api'
import { logger } from '@/utils/logger'

// Meses del año
const MESES = [
    { value: 1, label: 'Enero' },
    { value: 2, label: 'Febrero' },
    { value: 3, label: 'Marzo' },
    { value: 4, label: 'Abril' },
    { value: 5, label: 'Mayo' },
    { value: 6, label: 'Junio' },
    { value: 7, label: 'Julio' },
    { value: 8, label: 'Agosto' },
    { value: 9, label: 'Septiembre' },
    { value: 10, label: 'Octubre' },
    { value: 11, label: 'Noviembre' },
    { value: 12, label: 'Diciembre' }
]

interface FormatoContraloria {
    id: string
    nombre: string
    descripcion: string
    columnas: number
    endpoint: string
    tipo: 'ingresos' | 'gastos' | 'general'
    color: string
    icon: React.ReactNode
}

const FORMATOS: FormatoContraloria[] = [
    {
        id: 'F06_AGR',
        nombre: 'FORMATO 6. Ejecución Presupuestal de Ingresos',
        descripcion: 'Presupuesto inicial, adiciones, reducciones y recaudos por rubro de ingreso.',
        columnas: 6,
        endpoint: '/presupuestal/reportes/contraloria/f06/',
        tipo: 'ingresos',
        color: 'bg-emerald-500',
        icon: <TrendingUp className="h-5 w-5" />
    },
    {
        id: 'F06A_25_CDN',
        nombre: 'FORMATO 6A. Relación de Ingresos',
        descripcion: 'Detalle de cada recaudo: fecha, tercero pagador, concepto, valor, cuenta bancaria y banco.',
        columnas: 8,
        endpoint: '/presupuestal/reportes/contraloria/f06a/',
        tipo: 'ingresos',
        color: 'bg-green-500',
        icon: <FileCheck className="h-5 w-5" />
    },
    {
        id: 'F08A_AGR',
        nombre: 'FORMATO 8A. Modificaciones al Presupuesto de Ingresos',
        descripcion: 'Historial de modificaciones por acto administrativo: adiciones y reducciones.',
        columnas: 5,
        endpoint: '/presupuestal/reportes/contraloria/f08a/',
        tipo: 'ingresos',
        color: 'bg-teal-500',
        icon: <FileSpreadsheet className="h-5 w-5" />
    },
    {
        id: 'F07_AGR',
        nombre: 'FORMATO 7. Ejecución Presupuestal de Gastos',
        descripcion: 'Apropiación inicial, créditos, contracréditos, aplazamientos, reducciones, adiciones, RPs, OPs y pagos.',
        columnas: 13,
        endpoint: '/presupuestal/reportes/contraloria/f07/',
        tipo: 'gastos',
        color: 'bg-orange-500',
        icon: <TrendingDown className="h-5 w-5" />
    },
    {
        id: 'F07A_25_CDN',
        nombre: 'FORMATO 7A. Relación de Compromisos',
        descripcion: 'Detalle de RPs expedidos con información del CDP: número, fecha, valor, beneficiario.',
        columnas: 10,
        endpoint: '/presupuestal/reportes/contraloria/f07a/',
        tipo: 'gastos',
        color: 'bg-amber-500',
        icon: <FileSpreadsheet className="h-5 w-5" />
    },
    {
        id: 'F08B_AGR',
        nombre: 'FORMATO 8B. Modificaciones al Presupuesto de Egresos',
        descripcion: 'Adiciones, reducciones, créditos, contracréditos, aplazamientos y desaplazamientos.',
        columnas: 9,
        endpoint: '/presupuestal/reportes/contraloria/f08b/',
        tipo: 'gastos',
        color: 'bg-purple-500',
        icon: <FileSpreadsheet className="h-5 w-5" />
    },
    {
        id: 'F7B1_25_CDN',
        nombre: 'FORMATO 7B1. Relación de Pagos',
        descripcion: 'Detalle completo de pagos: tipo, fuente, beneficiario, descuentos, banco y cuenta.',
        columnas: 16,
        endpoint: '/presupuestal/reportes/contraloria/f7b1/',
        tipo: 'gastos',
        color: 'bg-red-500',
        icon: <TrendingDown className="h-5 w-5" />
    },
    {
        id: 'F7B2_25_CDN',
        nombre: 'FORMATO 7B2. Pagos Sin Afectación Presupuestal',
        descripcion: 'Pagos de aportes a seguridad social, transferencias de fondos y otros sin afectación.',
        columnas: 11,
        endpoint: '/presupuestal/reportes/contraloria/f7b2/',
        tipo: 'gastos',
        color: 'bg-rose-500',
        icon: <FileCheck className="h-5 w-5" />
    },
    {
        id: 'F10_25_CDN',
        nombre: 'FORMATO 10. Ejecución Reserva Presupuestal',
        descripcion: 'Reservas constituidas, modificaciones, valor definitivo y pagos ejecutados.',
        columnas: 9,
        endpoint: '/presupuestal/reportes/contraloria/f10/',
        tipo: 'gastos',
        color: 'bg-indigo-500',
        icon: <FileSpreadsheet className="h-5 w-5" />
    },
    {
        id: 'F11_25_CDN',
        nombre: 'FORMATO 11. Cuentas Por Pagar',
        descripcion: 'Pagos de compromisos de vigencia anterior no cancelados (Cuentas por Pagar).',
        columnas: 16,
        endpoint: '/presupuestal/reportes/contraloria/f11/',
        tipo: 'gastos',
        color: 'bg-slate-500',
        icon: <FileCheck className="h-5 w-5" />
    }
]

export default function ReportesContraloria() {
    const { vigenciaActual } = useVigenciaContext()
    // CRÍTICO: vigenciaActual es siempre un objeto {anio, ...} o null.
    // Nunca usar año del sistema como fallback.
    const vigenciaAnio: number = vigenciaActual?.anio ?? 0

    const [mesSeleccionado, setMesSeleccionado] = useState<number>(new Date().getMonth() + 1)
    const [descargando, setDescargando] = useState<string | null>(null)

    const descargarFormato = async (formato: FormatoContraloria) => {
        setDescargando(formato.id)

        try {
            toast.info(`Generando ${formato.id}...`, {
                description: 'Preparando archivo CSV para descarga'
            })

            const response = await api.get(formato.endpoint, {
                params: {
                    vigencia: vigenciaAnio,
                    mes: mesSeleccionado
                },
                responseType: 'blob'
            })

            // Obtener nombre del archivo del header o generar uno
            const contentDisposition = response.headers['content-disposition']
            let filename = `Formato_${vigenciaAnio}${mesSeleccionado.toString().padStart(2, '0')}_${formato.id}.csv`

            if (contentDisposition) {
                const filenameMatch = contentDisposition.match(/filename="?([^"]+)"?/)
                if (filenameMatch) {
                    filename = filenameMatch[1]
                }
            }

            // Crear blob y descargar
            const blob = new Blob([response.data], { type: 'text/csv;charset=utf-8' })
            const url = window.URL.createObjectURL(blob)
            const link = document.createElement('a')
            link.href = url
            link.setAttribute('download', filename)
            document.body.appendChild(link)
            link.click()
            link.remove()
            window.URL.revokeObjectURL(url)

            toast.success(`${formato.id} descargado`, {
                description: `Archivo: ${filename}`
            })
        } catch (error) {
            logger.error('Error descargando formato:', error)
            toast.error(`Error al descargar ${formato.id}`, {
                description: 'Intente nuevamente o contacte soporte'
            })
        } finally {
            setDescargando(null)
        }
    }

    const descargarTodos = async () => {
        for (const formato of FORMATOS) {
            await descargarFormato(formato)
            // Pequeña pausa entre descargas
            await new Promise(resolve => setTimeout(resolve, 500))
        }
    }

    return (
        <div className="space-y-6">
            {/* Header */}
            <Card className="border-pres-border shadow-sm bg-gradient-to-r from-slate-800 to-slate-700">
                <CardHeader className="pb-4">
                    <div className="flex items-start justify-between">
                        <div className="flex items-center gap-4">
                            <div className="p-3 bg-white/10 rounded-xl">
                                <Shield className="h-8 w-8 text-white" />
                            </div>
                            <div>
                                <CardTitle className="text-xl font-bold text-white">
                                    Reportes para Contraloría
                                </CardTitle>
                                <CardDescription className="text-slate-300">
                                    Formatos CSV para Rendición de Cuentas - Sistema Integral de Auditoría (SIA)
                                </CardDescription>
                            </div>
                        </div>
                        <Badge variant="outline" className="text-white border-white/30 bg-white/10">
                            Vigencia {vigenciaAnio}
                        </Badge>
                    </div>
                </CardHeader>
            </Card>

            {/* Filtros y Acciones */}
            <Card className="border-pres-border shadow-sm bg-pres-bg-card transition-colors">
                <CardContent className="p-6">
                    <div className="flex flex-wrap items-end gap-4">
                        <div className="flex-1 min-w-[200px] max-w-[300px]">
                            <label className="text-sm font-medium text-pres-text-secondary mb-2 block">
                                <Calendar className="h-4 w-4 inline mr-1" />
                                Período de Corte
                            </label>
                            <Select
                                value={String(mesSeleccionado)}
                                onValueChange={(v) => setMesSeleccionado(Number(v))}
                            >
                                <SelectTrigger className="h-10">
                                    <SelectValue placeholder="Seleccionar mes" />
                                </SelectTrigger>
                                <SelectContent>
                                    {MESES.map(mes => (
                                        <SelectItem key={mes.value} value={String(mes.value)}>
                                            {mes.label} {vigenciaAnio}
                                        </SelectItem>
                                    ))}
                                </SelectContent>
                            </Select>
                        </div>

                        <Button
                            onClick={descargarTodos}
                            disabled={descargando !== null}
                            className="h-10 bg-slate-700 hover:bg-slate-800"
                        >
                            <Download className={cn("h-4 w-4 mr-2", descargando && "animate-pulse")} />
                            Descargar Todos
                        </Button>
                    </div>

                    {/* Info */}
                    <div className="mt-4 p-3 bg-blue-50 dark:bg-blue-950/40 rounded-lg border border-blue-100 dark:border-blue-900">
                        <div className="flex gap-2">
                            <Info className="h-4 w-4 text-blue-600 dark:text-blue-400 mt-0.5 flex-shrink-0" />
                            <div className="text-sm text-blue-700 dark:text-blue-300">
                                <p className="font-medium">Instrucciones:</p>
                                <ul className="mt-1 space-y-1 text-blue-600 dark:text-blue-400">
                                    <li>• Los archivos CSV se generan con el formato requerido por el SIA</li>
                                    <li>• El código presupuestal usado es el campo "Contraloría" o CUIPO del rubro</li>
                                    <li>• Los valores monetarios NO incluyen separador de miles</li>
                                    <li>• Las fechas están en formato YYYY/MM/DD</li>
                                </ul>
                            </div>
                        </div>
                    </div>
                </CardContent>
            </Card>

            {/* Lista de Formatos */}
            <div className="grid md:grid-cols-2 gap-4">
                {FORMATOS.map((formato) => (
                    <Card
                        key={formato.id}
                        className={cn(
                            "border-pres-border shadow-sm hover:shadow-md transition-all cursor-pointer bg-pres-bg-card",
                            descargando === formato.id && "ring-2 ring-blue-500"
                        )}
                    >
                        <CardContent className="p-6">
                            <div className="flex items-start gap-4">
                                <div className={cn(
                                    "p-3 rounded-xl text-white",
                                    formato.color
                                )}>
                                    {formato.icon}
                                </div>
                                <div className="flex-1">
                                    <div className="flex items-center gap-2 mb-1">
                                        <h3 className="font-semibold text-pres-text">{formato.id}</h3>
                                        <Badge
                                            variant="outline"
                                            className={cn(
                                                "text-xs",
                                                formato.tipo === 'ingresos'
                                                    ? "border-green-200 bg-green-50 text-green-700 dark:border-green-800 dark:bg-green-950/50 dark:text-green-400"
                                                    : "border-orange-200 bg-orange-50 text-orange-700 dark:border-orange-800 dark:bg-orange-950/50 dark:text-orange-400"
                                            )}
                                        >
                                            {formato.tipo === 'ingresos' ? 'Ingresos' : 'Gastos'}
                                        </Badge>
                                        <Badge variant="secondary" className="text-xs">
                                            {formato.columnas} columnas
                                        </Badge>
                                    </div>
                                    <p className="text-sm text-pres-text-secondary mb-3">
                                        {formato.descripcion}
                                    </p>
                                    <Button
                                        onClick={() => descargarFormato(formato)}
                                        disabled={descargando !== null}
                                        variant="outline"
                                        size="sm"
                                        className="w-full"
                                    >
                                        {descargando === formato.id ? (
                                            <>
                                                <RefreshCw className="h-4 w-4 mr-2 animate-spin" />
                                                Generando...
                                            </>
                                        ) : (
                                            <>
                                                <Download className="h-4 w-4 mr-2" />
                                                Descargar CSV
                                            </>
                                        )}
                                    </Button>
                                </div>
                            </div>
                        </CardContent>
                    </Card>
                ))}
            </div>

            {/* Información Adicional */}
            <Card className="border-pres-border shadow-sm bg-pres-bg-card transition-colors">
                <CardContent className="p-6">
                    <h3 className="font-semibold text-pres-text mb-4 flex items-center gap-2">
                        <FileSpreadsheet className="h-5 w-5 text-pres-text-secondary" />
                        Especificaciones Técnicas del CSV
                    </h3>
                    <div className="grid md:grid-cols-2 lg:grid-cols-3 gap-4 text-sm">
                        <div className="p-3 bg-pres-bg-inset rounded-lg">
                            <p className="font-medium text-pres-text-secondary">Formato de Archivo</p>
                            <p className="text-pres-text-muted">Texto plano (.CSV)</p>
                        </div>
                        <div className="p-3 bg-pres-bg-inset rounded-lg">
                            <p className="font-medium text-pres-text-secondary">Separador</p>
                            <p className="text-pres-text-muted">Coma (,)</p>
                        </div>
                        <div className="p-3 bg-pres-bg-inset rounded-lg">
                            <p className="font-medium text-pres-text-secondary">Formato Numérico</p>
                            <p className="text-pres-text-muted">Sin miles, punto decimal</p>
                        </div>
                        <div className="p-3 bg-pres-bg-inset rounded-lg">
                            <p className="font-medium text-pres-text-secondary">Formato Fecha</p>
                            <p className="text-pres-text-muted">YYYY/MM/DD</p>
                        </div>
                        <div className="p-3 bg-pres-bg-inset rounded-lg">
                            <p className="font-medium text-pres-text-secondary">Campos Vacíos</p>
                            <p className="text-pres-text-muted">ND (texto) o 0 (numérico)</p>
                        </div>
                        <div className="p-3 bg-pres-bg-inset rounded-lg">
                            <p className="font-medium text-pres-text-secondary">Tamaño Máximo</p>
                            <p className="text-pres-text-muted">4096 KB por archivo</p>
                        </div>
                    </div>
                </CardContent>
            </Card>
        </div>
    )
}
