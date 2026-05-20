/**
 * ExportacionReportesPage
 * ────────────────────────
 * Página principal para generar y descargar reportes contables
 * para las plataformas CHIP, SIA Contralorías y SUI.
 */

import React, { useState, useEffect, useCallback } from 'react'
import { useVigenciaContext } from '@/contexts/VigenciaContextDefinition'
import { Card, CardContent, CardHeader, CardTitle, CardDescription } from '@/components/ui/card'
import { Button } from '@/components/ui/button'
import { Badge } from '@/components/ui/badge'
import { Alert, AlertDescription, AlertTitle } from '@/components/ui/alert'
import { Tabs, TabsContent, TabsList, TabsTrigger } from '@/components/ui/tabs'
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select'
import { toast } from 'sonner'
import {
    Loader2,
    FileText,
    FileSpreadsheet,
    FileCode,
    Download,
    CheckCircle2,
    AlertTriangle,
    Clock,
    Calendar,
    BarChart3,
    History,
    RefreshCw,
    Building2,
    ShieldCheck,
    ClipboardList,
} from 'lucide-react'

import LayoutContabilidad from '../components/LayoutContabilidad'
import ExportacionReportesService from '../services/exportacion-reportes.service'
import { logger } from '@/utils/logger'
import type {
    ResultadoExportacion,
    DashboardReportes,
    ReporteGenerado,
} from '../types/reportes.types'

// ── Configuración de formularios disponibles ──

const FORMULARIOS_CHIP = [
    {
        id: 'CGN2015_001', nombre: 'CGN2015_001 — Saldos y Movimientos',
        desc: 'Saldos iniciales, débitos, créditos y saldo final por cada cuenta contable.',
        formato: 'TXT', frecuencia: 'Trimestral / Anual', icono: '📊',
    },
    {
        id: 'CGN2015_002', nombre: 'CGN2015_002 — Operaciones Recíprocas',
        desc: 'Transacciones realizadas con otras entidades públicas reportantes al CHIP.',
        formato: 'TXT', frecuencia: 'Trimestral / Anual', icono: '🔄',
    },
    {
        id: 'CGN2016C01', nombre: 'CGN2016-C01 — Variaciones Significativas',
        desc: 'Variaciones que superen el % establecido por la CGN.',
        formato: 'TXT', frecuencia: 'Anual', icono: '📈',
    },
    {
        id: 'BDME', nombre: 'CGN2009 — BDME Deudores Morosos',
        desc: 'Boletín de Deudores Morosos del Estado. Ley 901/2004.',
        formato: 'TXT', frecuencia: 'Semestral', icono: '⚠️',
    },
    {
        id: 'ECIC', nombre: 'CGN2016 — ECIC Control Interno',
        desc: 'Evaluación del Sistema de Control Interno Contable.',
        formato: 'TXT', frecuencia: 'Anual', icono: '✅',
    },
]

const FORMULARIOS_SIA = [
    {
        id: 'F01', nombre: 'F01 — Balance / Catálogo de Cuentas',
        desc: 'Saldos de todas las cuentas contables para la Contraloría.',
        formato: 'CSV', frecuencia: 'Anual', icono: '📋',
    },
    {
        id: 'F03', nombre: 'F03 — Cuentas Bancarias',
        desc: 'Conciliación de cuentas bancarias con extractos.',
        formato: 'CSV', frecuencia: 'Mensual', icono: '🏦',
    },
    {
        id: 'F06A', nombre: 'F06A — Relación de Ingresos',
        desc: 'Detalle de ingresos por concepto y participación porcentual.',
        formato: 'CSV', frecuencia: 'Anual', icono: '💰',
    },
]

const FORMULARIOS_SUI = [
    {
        id: 'FC01', nombre: 'FC01 — Gastos Operativos por Servicio',
        desc: 'Distribución de gastos entre Acueducto, Alcantarillado, Aseo y Administración.',
        formato: 'CSV', frecuencia: 'Anual', icono: '🏗️',
    },
    {
        id: 'FC04', nombre: 'FC04 — Subsidios y Contribuciones',
        desc: 'Balance entre subsidios otorgados y contribuciones recibidas por servicio.',
        formato: 'CSV', frecuencia: 'Anual', icono: '📊',
    },
    {
        id: 'FC09', nombre: 'FC09 — Costo de Ventas por Servicio',
        desc: 'Costos de ventas distribuidos por servicio público.',
        formato: 'CSV', frecuencia: 'Anual', icono: '🧾',
    },
]

// ── Helpers de estilo ──

const estadoColor: Record<string, string> = {
    PENDIENTE: 'bg-gray-100 text-gray-700',
    GENERADO: 'bg-blue-100 text-blue-700',
    ENVIADO: 'bg-amber-100 text-amber-700',
    ACEPTADO: 'bg-green-100 text-green-700',
    RECHAZADO: 'bg-red-100 text-red-700',
    ERROR: 'bg-red-100 text-red-700',
}

// alertaColor se usará cuando se implemente el componente de calendario inline
// const alertaColor: Record<EstadoAlerta, string> = { ... }

// ── Componente Principal ──

const ExportacionReportesPage: React.FC = () => {
    // CRÍTICO: usar vigenciaActual del contexto, nunca new Date().getFullYear()
    const { vigenciaActual } = useVigenciaContext()

    const [activeTab, setActiveTab] = useState('chip')
    const [vigencia, setVigencia] = useState(0) // Se sincroniza con vigenciaActual
    const [semestre, setSemestre] = useState<1 | 2>(1)
    const [generando, setGenerando] = useState<string | null>(null)
    const [ultimoResultado, setUltimoResultado] = useState<ResultadoExportacion | null>(null)
    const [dashboard, setDashboard] = useState<DashboardReportes | null>(null)
    const [historial, setHistorial] = useState<ReporteGenerado[]>([])
    const [loadingDashboard, setLoadingDashboard] = useState(false)

    // Sincronizar vigencia con la vigencia activa del contexto global
    useEffect(() => {
        if (vigenciaActual?.anio) {
            setVigencia(vigenciaActual.anio)
        }
    }, [vigenciaActual?.anio])

    // Vigencias disponibles — centradas en la vigenciaActual, no en el año del SO
    const vigencias = vigenciaActual?.anio
        ? Array.from({ length: 5 }, (_, i) => (vigenciaActual.anio) - i)
        : []

    // ── Cargar dashboard ──
    const cargarDashboard = useCallback(async () => {
        setLoadingDashboard(true)
        try {
            const [dashRes, histRes] = await Promise.all([
                ExportacionReportesService.getDashboard(),
                ExportacionReportesService.getHistorial({ limit: 10 }),
            ])
            if (dashRes.success) setDashboard(dashRes.data)
            if (histRes.success) setHistorial(histRes.data)
        } catch (err) {
            logger.error('Error cargando dashboard:', err)
        } finally {
            setLoadingDashboard(false)
        }
    }, [])

    useEffect(() => { cargarDashboard() }, [cargarDashboard])

    // ── Generar reporte ──
    const handleGenerar = async (formularioId: string) => {
        setGenerando(formularioId)
        setUltimoResultado(null)

        try {
            let resultado: ResultadoExportacion

            switch (formularioId) {
                // CHIP
                case 'CGN2015_001':
                case 'CGN2015_002':
                case 'CGN2016C01':
                    resultado = await ExportacionReportesService.generarChipICPC({
                        vigencia,
                        formulario: formularioId as 'CGN2015_001' | 'CGN2015_002' | 'CGN2016C01',
                    })
                    break
                case 'BDME':
                    resultado = await ExportacionReportesService.generarChipBDME({
                        vigencia, semestre
                    })
                    break
                case 'ECIC':
                    resultado = await ExportacionReportesService.generarChipECIC({ vigencia })
                    break

                // SIA
                case 'F01':
                    resultado = await ExportacionReportesService.generarSiaF01({ vigencia })
                    break
                case 'F03':
                    resultado = await ExportacionReportesService.generarSiaF03({ vigencia, mes: 12 })
                    break
                case 'F06A':
                    resultado = await ExportacionReportesService.generarSiaF06A({ vigencia })
                    break

                // SUI
                case 'FC01':
                    resultado = await ExportacionReportesService.generarSuiFC01({
                        fecha_inicio: `${vigencia}-01-01`,
                        fecha_fin: `${vigencia}-12-31`,
                    })
                    break
                case 'FC04':
                    resultado = await ExportacionReportesService.generarSuiFC04({ vigencia })
                    break
                case 'FC09':
                    resultado = await ExportacionReportesService.generarSuiFC09({
                        fecha_inicio: `${vigencia}-01-01`,
                        fecha_fin: `${vigencia}-12-31`,
                    })
                    break

                default:
                    toast.error('Formulario no reconocido')
                    return
            }

            setUltimoResultado(resultado)

            if (resultado.success) {
                toast.success(`${formularioId} generado exitosamente (${resultado.registros_count} registros)`)
                // Descargar automáticamente
                if (resultado.archivo && resultado.nombre_archivo) {
                    const mime = resultado.nombre_archivo.endsWith('.csv') ? 'text/csv' : 'text/plain'
                    ExportacionReportesService.descargarArchivo(resultado.archivo, resultado.nombre_archivo, mime)
                }
                // Refrescar dashboard
                cargarDashboard()
            } else {
                toast.error(resultado.message || `Error al generar ${formularioId}`)
            }
        } catch (err: unknown) {
            const message = err instanceof Error ? err.message : 'Error desconocido'
            toast.error(`Error: ${message}`)
        } finally {
            setGenerando(null)
        }
    }

    // ── Render tarjeta de formulario ──
    const renderFormularioCard = (form: typeof FORMULARIOS_CHIP[0]) => (
        <Card
            key={form.id}
            className="group hover:shadow-md transition-all duration-200 border-l-4 border-l-transparent hover:border-l-blue-500"
        >
            <CardContent className="p-4">
                <div className="flex items-start justify-between gap-3">
                    <div className="flex-1 min-w-0">
                        <div className="flex items-center gap-2 mb-1">
                            <span className="text-lg">{form.icono}</span>
                            <h4 className="font-semibold text-sm truncate">{form.nombre}</h4>
                        </div>
                        <p className="text-xs text-muted-foreground line-clamp-2 mb-2">{form.desc}</p>
                        <div className="flex gap-2">
                            <Badge variant="outline" className="text-[10px]">{form.formato}</Badge>
                            <Badge variant="secondary" className="text-[10px]">{form.frecuencia}</Badge>
                        </div>
                    </div>
                    <Button
                        size="sm"
                        className="shrink-0 bg-blue-600 hover:bg-blue-700 h-9"
                        disabled={generando !== null}
                        onClick={() => handleGenerar(form.id)}
                    >
                        {generando === form.id ? (
                            <Loader2 className="h-4 w-4 animate-spin mr-1" />
                        ) : (
                            <Download className="h-4 w-4 mr-1" />
                        )}
                        Generar
                    </Button>
                </div>
            </CardContent>
        </Card>
    )

    return (
        <LayoutContabilidad
            title="Exportación de Reportes"
            subtitle="Genere y descargue reportes para cargue en CHIP, SIA Contralorías y SUI"
        >
            {/* ── Barra de controles ── */}
            <div className="flex flex-wrap items-center gap-4 mb-6">
                <div className="flex items-center gap-2">
                    <Calendar className="h-4 w-4 text-muted-foreground" />
                    <Select value={String(vigencia)} onValueChange={(v) => setVigencia(Number(v))}>
                        <SelectTrigger className="w-[130px] h-9">
                            <SelectValue placeholder="Vigencia" />
                        </SelectTrigger>
                        <SelectContent>
                            {vigencias.map(v => (
                                <SelectItem key={v} value={String(v)}>{v}</SelectItem>
                            ))}
                        </SelectContent>
                    </Select>
                </div>

                <Button
                    variant="outline"
                    size="sm"
                    onClick={cargarDashboard}
                    disabled={loadingDashboard}
                >
                    <RefreshCw className={`h-4 w-4 mr-1 ${loadingDashboard ? 'animate-spin' : ''}`} />
                    Actualizar
                </Button>

                {/* Métricas rápidas */}
                {dashboard && (
                    <div className="flex gap-3 ml-auto">
                        <div className="flex items-center gap-1.5 px-3 py-1.5 bg-blue-50 rounded-lg border border-blue-200">
                            <BarChart3 className="h-4 w-4 text-blue-600" />
                            <span className="text-xs font-semibold text-blue-700">
                                {dashboard.total_reportes} reportes generados
                            </span>
                        </div>
                        {dashboard.proximos_vencimientos.length > 0 && (
                            <div className="flex items-center gap-1.5 px-3 py-1.5 bg-amber-50 rounded-lg border border-amber-200">
                                <Clock className="h-4 w-4 text-amber-600" />
                                <span className="text-xs font-semibold text-amber-700">
                                    {dashboard.proximos_vencimientos.length} próximos a vencer
                                </span>
                            </div>
                        )}
                    </div>
                )}
            </div>

            {/* ── Resultado del último reporte ── */}
            {ultimoResultado && (
                <Alert className={`mb-6 ${ultimoResultado.success ? 'bg-green-50 border-green-200' : 'bg-red-50 border-red-200'}`}>
                    {ultimoResultado.success ? (
                        <CheckCircle2 className="h-4 w-4 text-green-600" />
                    ) : (
                        <AlertTriangle className="h-4 w-4 text-red-600" />
                    )}
                    <AlertTitle>{ultimoResultado.success ? 'Reporte generado exitosamente' : 'Error al generar'}</AlertTitle>
                    <AlertDescription className="text-xs">
                        {ultimoResultado.success ? (
                            <>
                                <strong>{ultimoResultado.nombre_archivo}</strong> — {ultimoResultado.registros_count} registros.
                                El archivo ha sido descargado automáticamente.
                            </>
                        ) : (
                            ultimoResultado.message || 'Ocurrió un error durante la generación.'
                        )}
                    </AlertDescription>
                </Alert>
            )}

            {/* ── Tabs por plataforma ── */}
            <Tabs value={activeTab} onValueChange={setActiveTab}>
                <TabsList className="grid w-full grid-cols-4 mb-6">
                    <TabsTrigger value="chip" className="gap-2">
                        <ShieldCheck className="h-4 w-4" />
                        CHIP
                    </TabsTrigger>
                    <TabsTrigger value="sia" className="gap-2">
                        <ClipboardList className="h-4 w-4" />
                        SIA Contralorías
                    </TabsTrigger>
                    <TabsTrigger value="sui" className="gap-2">
                        <Building2 className="h-4 w-4" />
                        SUI
                    </TabsTrigger>
                    <TabsTrigger value="historial" className="gap-2">
                        <History className="h-4 w-4" />
                        Historial
                    </TabsTrigger>
                </TabsList>

                {/* ── Tab CHIP ── */}
                <TabsContent value="chip">
                    <div className="grid gap-4 lg:grid-cols-2">
                        <div className="lg:col-span-2">
                            <Card className="border-t-4 border-t-indigo-600 mb-4">
                                <CardHeader className="pb-2">
                                    <CardTitle className="text-lg flex items-center gap-2">
                                        <ShieldCheck className="h-5 w-5 text-indigo-600" />
                                        CHIP — Consolidador de Hacienda e Información Pública
                                    </CardTitle>
                                    <CardDescription>
                                        Archivos planos TXT (tab-delimited, ANSI) para cargue en CHIP Local.
                                        Incluye ICPC, BDME y ECIC.
                                    </CardDescription>
                                </CardHeader>
                            </Card>
                        </div>

                        {/* Selector de semestre para BDME */}
                        <div className="lg:col-span-2 flex items-center gap-3 px-1">
                            <span className="text-xs text-muted-foreground">Semestre BDME:</span>
                            <Select value={String(semestre)} onValueChange={(v) => setSemestre(Number(v) as 1 | 2)}>
                                <SelectTrigger className="w-[180px] h-8">
                                    <SelectValue />
                                </SelectTrigger>
                                <SelectContent>
                                    <SelectItem value="1">Primer Semestre (Ene–Jun)</SelectItem>
                                    <SelectItem value="2">Segundo Semestre (Jul–Dic)</SelectItem>
                                </SelectContent>
                            </Select>
                        </div>

                        {FORMULARIOS_CHIP.map(renderFormularioCard)}
                    </div>
                </TabsContent>

                {/* ── Tab SIA ── */}
                <TabsContent value="sia">
                    <div className="grid gap-4 lg:grid-cols-2">
                        <div className="lg:col-span-2">
                            <Card className="border-t-4 border-t-emerald-600 mb-4">
                                <CardHeader className="pb-2">
                                    <CardTitle className="text-lg flex items-center gap-2">
                                        <ClipboardList className="h-5 w-5 text-emerald-600" />
                                        SIA Contralorías — Sistema de Información de Auditoría
                                    </CardTitle>
                                    <CardDescription>
                                        Archivos CSV (coma como separador, UTF-8) para cargue en la plataforma
                                        SIA de la Contraloría General de la República.
                                    </CardDescription>
                                </CardHeader>
                            </Card>
                        </div>
                        {FORMULARIOS_SIA.map(renderFormularioCard)}
                    </div>
                </TabsContent>

                {/* ── Tab SUI ── */}
                <TabsContent value="sui">
                    <div className="grid gap-4 lg:grid-cols-2">
                        <div className="lg:col-span-2">
                            <Card className="border-t-4 border-t-cyan-600 mb-4">
                                <CardHeader className="pb-2">
                                    <CardTitle className="text-lg flex items-center gap-2">
                                        <Building2 className="h-5 w-5 text-cyan-600" />
                                        SUI — Sistema Único de Información
                                    </CardTitle>
                                    <CardDescription>
                                        Formularios financieros para la SSPD. Exclusivo para EICE.
                                        Requiere centros de servicio (ACU/ALC/ASE) configurados.
                                    </CardDescription>
                                </CardHeader>
                            </Card>
                        </div>

                        <Alert className="lg:col-span-2 bg-blue-50 border-blue-200">
                            <Building2 className="h-4 w-4" />
                            <AlertTitle>Información SUI</AlertTitle>
                            <AlertDescription className="text-xs">
                                Los formularios FC requieren que su empresa tenga configurados los
                                <strong> Centros de Servicio</strong> (Acueducto, Alcantarillado, Aseo)
                                y que los asientos contables estén distribuidos por servicio.
                            </AlertDescription>
                        </Alert>

                        {FORMULARIOS_SUI.map(renderFormularioCard)}
                    </div>
                </TabsContent>

                {/* ── Tab Historial ── */}
                <TabsContent value="historial">
                    <Card>
                        <CardHeader className="border-b bg-gray-50/50">
                            <CardTitle className="text-lg flex items-center gap-2">
                                <History className="h-5 w-5" />
                                Historial de Reportes Generados
                            </CardTitle>
                            <CardDescription>
                                Últimas 10 generaciones registradas en el sistema.
                            </CardDescription>
                        </CardHeader>
                        <CardContent className="p-0">
                            {historial.length === 0 ? (
                                <div className="flex flex-col items-center py-16 text-muted-foreground">
                                    <FileText className="h-12 w-12 mb-3 opacity-30" />
                                    <p className="text-sm font-medium">No hay reportes generados aún</p>
                                    <p className="text-xs">Genere su primer reporte desde las pestañas CHIP, SIA o SUI.</p>
                                </div>
                            ) : (
                                <div className="divide-y">
                                    {historial.map((rep) => (
                                        <div key={rep.id} className="flex items-center gap-4 px-6 py-3 hover:bg-gray-50/50 transition-colors">
                                            <div className="shrink-0">
                                                {rep.formato_archivo === 'TXT' && <FileText className="h-8 w-8 text-indigo-500" />}
                                                {rep.formato_archivo === 'CSV' && <FileSpreadsheet className="h-8 w-8 text-emerald-500" />}
                                                {rep.formato_archivo === 'XBRL' && <FileCode className="h-8 w-8 text-cyan-500" />}
                                                {!['TXT', 'CSV', 'XBRL'].includes(rep.formato_archivo) && (
                                                    <FileText className="h-8 w-8 text-gray-400" />
                                                )}
                                            </div>
                                            <div className="flex-1 min-w-0">
                                                <p className="text-sm font-semibold truncate">
                                                    {rep.nombre_archivo || `${rep.plataforma_display} — ${rep.categoria}`}
                                                </p>
                                                <p className="text-xs text-muted-foreground">
                                                    {rep.periodo} • {rep.generado_por} •{' '}
                                                    {rep.fecha_generacion
                                                        ? new Date(rep.fecha_generacion).toLocaleString('es-CO')
                                                        : 'Sin fecha'}
                                                </p>
                                            </div>
                                            <Badge className={`shrink-0 text-[10px] ${estadoColor[rep.estado] || ''}`}>
                                                {rep.estado_display || rep.estado}
                                            </Badge>
                                            <span className="text-xs text-muted-foreground shrink-0">
                                                {rep.tamano_bytes > 0
                                                    ? `${(rep.tamano_bytes / 1024).toFixed(1)} KB`
                                                    : ''
                                                }
                                            </span>
                                        </div>
                                    ))}
                                </div>
                            )}
                        </CardContent>
                    </Card>
                </TabsContent>
            </Tabs>
        </LayoutContabilidad>
    )
}

export default ExportacionReportesPage
