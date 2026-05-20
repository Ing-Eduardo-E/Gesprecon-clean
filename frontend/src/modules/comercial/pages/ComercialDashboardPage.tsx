import React, { useRef, useEffect } from 'react';
import {
    Users,
    FileText,
    TrendingUp,
    Activity,
    AlertCircle,
    ArrowLeft,
    DollarSign,
    CheckCircle,
    BarChart3,
    Clock,
    CalendarOff,
    Cloud,
    Radio,
    ArrowRight
} from 'lucide-react';
import { useNavigate } from 'react-router-dom';
import { useVigenciaContext } from '@/contexts/VigenciaContextDefinition';

export const ComercialDashboardPage: React.FC = () => {
    const { vigenciaActual } = useVigenciaContext();
    const navigate = useNavigate();

    // Datos simulados (Mock) idénticos al proyecto Comercial original adaptado a nuestra estructura
    const stats = {
        subscribers: { total: 3892, active: 2451, suspended: 421, inactive: 1020 },
        invoices: { totalDue: "142000000", totalInvoices: 5200, unpaid: 142, paid: 5058 },
        payments: { totalCollected: "45200000", totalPayments: 420 },
        activePeriod: { code: "2025-02", status: "open", timelyPaymentDate: "15/02/2025" }
    };

    const subscriberData = stats.subscribers;
    const invoiceData = stats.invoices;
    const paymentData = stats.payments;
    const activePeriod = stats.activePeriod;

    const formatCurrency = (val: string | number) => {
        const num = typeof val === "string" ? parseFloat(val) : val;
        return new Intl.NumberFormat("es-CO", { style: "currency", currency: "COP", minimumFractionDigits: 2 }).format(num);
    };

    const activePct = subscriberData.total > 0 ? ((subscriberData.active / subscriberData.total) * 100).toFixed(1) : "0";
    const suspendedPct = subscriberData.total > 0 ? ((subscriberData.suspended / subscriberData.total) * 100).toFixed(1) : "0";
    const inactivePct = subscriberData.total > 0 ? ((subscriberData.inactive / subscriberData.total) * 100).toFixed(1) : "0";


    if (!vigenciaActual) {
        return (
            <div className="flex h-[50vh] items-center justify-center">
                <div className="text-center">
                    <AlertCircle className="mx-auto h-12 w-12 text-comercial-accent-cyan animate-pulse" />
                    <h2 className="mt-4 text-xl font-bold text-comercial-text">Cargando contexto de vigencia...</h2>
                </div>
            </div>
        );
    }

    return (
        <div className="p-4 md:p-8 space-y-6 animate-fade-in relative">
            {/* Top Navigation Bar / Quick Action */}
            <div className="flex items-center text-sm font-semibold tracking-wide text-comercial-text-muted mb-6">
                <button
                    onClick={() => navigate('/dashboard')}
                    className="flex items-center gap-2 hover:text-comercial-accent-cyan transition-colors"
                >
                    <ArrowLeft className="w-4 h-4" />
                    VOLVER A MÓDULOS
                </button>
                <span className="mx-3 text-comercial-border-subtle">|</span>
                <span className="text-comercial-accent-cyan">SISTEMA COMERCIAL</span>
            </div>

            {/* Header del Dashboard */}
            <div className="flex flex-col md:flex-row md:items-center justify-between gap-4">
                <div>
                    <h1 className="text-3xl font-bold tracking-tight text-comercial-text flex items-center gap-3">
                        Panel de Control Comercial
                        <span className="text-sm px-3 py-1 bg-comercial-bg-deep text-comercial-accent-cyan border border-comercial-accent-cyan/30 rounded-full font-black tracking-widest">
                            VIGENCIA {vigenciaActual.anio}
                        </span>
                    </h1>
                    <p className="text-lg text-comercial-text-muted mt-2">
                        Resumen general de facturación, recaudos y estado del servicio.
                    </p>
                </div>
                <div className="flex gap-3">
                    <button className="inline-flex items-center px-4 py-2 bg-comercial-bg-inset text-comercial-text border border-comercial-border-subtle rounded-lg hover:brightness-95 transition-all font-bold shadow-sm">
                        Exportar Reporte
                    </button>
                    <button className="inline-flex items-center px-4 py-2 bg-comercial-accent-cyan text-white rounded-lg hover:brightness-110 transition-all font-bold shadow-sm">
                        Preliquidación Mensual
                    </button>
                </div>
            </div>

            {/* Tarjetas de Métricas (KPIs) */}
            <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6">
                <KpiCard
                    title="Suscriptores Activos"
                    value={subscriberData.active.toLocaleString("es-CO")}
                    subtitle={`Total base: ${subscriberData.total.toLocaleString("es-CO")}`}
                    icon={Users}
                    color="primary"
                />
                <KpiCard
                    title="Cartera Total"
                    value={formatCurrency(invoiceData.totalDue)}
                    subtitle={`${invoiceData.unpaid} facturas pendientes`}
                    icon={DollarSign}
                    color="warning"
                />
                <KpiCard
                    title="Recaudos"
                    value={formatCurrency(paymentData.totalCollected)}
                    subtitle={`${paymentData.totalPayments} pagos registrados`}
                    icon={TrendingUp}
                    color="info"
                />
                <KpiCard
                    title="Facturas Pagadas"
                    value={String(invoiceData.paid)}
                    subtitle={`de ${invoiceData.totalInvoices} emitidas`}
                    icon={CheckCircle}
                    color="success"
                />
            </div>

            {/* Main Content Row - 2/3 + 1/3 */}
            <div className="grid grid-cols-1 lg:grid-cols-3 gap-8">
                {/* Left Column */}
                <div className="lg:col-span-2 space-y-8">
                    {/* Subscriber Status */}
                    <div className="comercial-card p-6 border border-comercial-border-subtle bg-comercial-bg/50 shadow-sm rounded-xl">
                        <div className="flex items-center justify-between mb-6">
                            <h3 className="font-bold text-comercial-text flex items-center gap-2">
                                <BarChart3 className="h-5 w-5 text-comercial-text-muted" />
                                Estado de Suscriptores
                            </h3>
                            <button
                                onClick={() => navigate("/dashboard/comercial/suscriptores")}
                                className="text-comercial-accent-cyan text-sm font-medium hover:underline"
                            >
                                Ver detalles
                            </button>
                        </div>
                        <div className="space-y-6">
                            <StatusRow
                                label="Activos"
                                value={subscriberData.active}
                                pct={activePct}
                                barPct={subscriberData.total > 0 ? (subscriberData.active / subscriberData.total) * 100 : 0}
                                color="bg-comercial-accent-cyan"
                                textColor="text-comercial-accent-cyan"
                            />
                            <StatusRow
                                label="Suspendidos"
                                value={subscriberData.suspended}
                                pct={suspendedPct}
                                barPct={subscriberData.total > 0 ? Math.max((subscriberData.suspended / subscriberData.total) * 100, subscriberData.suspended > 0 ? 8 : 0) : 0}
                                color="bg-yellow-500"
                                textColor="text-yellow-500"
                            />
                            <StatusRow
                                label="Inactivos"
                                value={subscriberData.inactive}
                                pct={inactivePct}
                                barPct={subscriberData.total > 0 ? Math.max((subscriberData.inactive / subscriberData.total) * 100, subscriberData.inactive > 0 ? 5 : 0) : 0}
                                color="bg-comercial-text-muted/50"
                                textColor="text-comercial-text-muted"
                            />
                        </div>
                    </div>

                    {/* Ciclo de Facturación */}
                    {activePeriod ? (
                        <div className="comercial-card p-6 border border-comercial-border-subtle bg-comercial-bg/50 shadow-sm rounded-xl">
                            <h3 className="font-bold text-comercial-text flex items-center gap-2 mb-4">
                                <Clock className="h-5 w-5 text-comercial-text-muted" />
                                Ciclo de Facturación
                            </h3>
                            <div className="space-y-3">
                                <div className="flex items-center justify-between">
                                    <span className="text-sm text-comercial-text-muted">Periodo</span>
                                    <span className="text-sm font-semibold text-comercial-text">{activePeriod.code}</span>
                                </div>
                                <div className="flex items-center justify-between">
                                    <span className="text-sm text-comercial-text-muted">Estado</span>
                                    <span className={`text-xs px-2.5 py-0.5 rounded-full font-semibold border ${activePeriod.status === "open" ? "bg-comercial-accent-cyan/10 text-comercial-accent-cyan border-comercial-accent-cyan/20" : "bg-comercial-border-subtle text-comercial-text border-comercial-border-subtle/50"}`}>
                                        {activePeriod.status === "open" ? "Abierto" : activePeriod.status === "preliquidated" ? "Preliquidado" : "Cerrado"}
                                    </span>
                                </div>
                                <div className="flex items-center justify-between">
                                    <span className="text-sm text-comercial-text-muted">Pago Oportuno</span>
                                    <span className="text-sm font-medium text-comercial-text">{activePeriod.timelyPaymentDate}</span>
                                </div>
                            </div>
                        </div>
                    ) : (
                        <div className="bg-comercial-bg-inset p-10 rounded-xl border-2 border-dashed border-comercial-border-subtle flex flex-col items-center text-center">
                            <div className="w-16 h-16 bg-comercial-bg rounded-full flex items-center justify-center shadow-sm mb-4 border border-comercial-border-subtle/50">
                                <CalendarOff className="h-8 w-8 text-comercial-accent-cyan animate-pulse" />
                            </div>
                            <h3 className="text-xl font-bold text-comercial-text mb-2">Ciclo de Facturación</h3>
                            <p className="text-comercial-text-muted max-w-sm mb-6 text-sm">
                                No hay periodo activo actualmente. Por favor, configure un nuevo periodo en el módulo de facturación para iniciar procesos.
                            </p>
                            <button onClick={() => navigate("/dashboard/comercial/facturacion")} className="inline-flex items-center px-4 py-2 bg-comercial-text text-comercial-bg rounded-lg hover:brightness-110 transition-all font-bold gap-2 text-sm">
                                <AlertCircle className="h-4 w-4" />
                                Configurar Periodo
                            </button>
                        </div>
                    )}
                </div>

                {/* Right Column: Activity */}
                <div>
                    <div className="comercial-card p-6 border border-comercial-border-subtle bg-comercial-bg/50 shadow-sm rounded-xl h-full flex flex-col">
                        <h3 className="font-bold text-comercial-text flex items-center gap-2 mb-6">
                            <Clock className="h-5 w-5 text-comercial-text-muted" />
                            Actividad Reciente
                        </h3>
                        <div className="space-y-6 relative before:absolute before:left-[19px] before:top-2 before:bottom-2 before:w-px before:bg-comercial-border-subtle flex-1">
                            <div className="relative flex gap-4">
                                <div className="w-10 h-10 rounded-full bg-green-500/10 border border-green-500/20 flex items-center justify-center shrink-0 z-10">
                                    <Activity className="h-5 w-5 text-green-500" />
                                </div>
                                <div>
                                    <p className="font-bold text-comercial-text text-sm">Sistema Activo</p>
                                    <p className="text-xs text-comercial-text-muted">Todos los módulos operativos</p>
                                    <span className="text-[10px] text-comercial-text-muted/70 mt-1 block">Hace unos instantes</span>
                                </div>
                            </div>
                            <div className="relative flex gap-4">
                                <div className="w-10 h-10 rounded-full bg-comercial-bg-inset border border-comercial-border-subtle flex items-center justify-center shrink-0 z-10">
                                    <FileText className="h-5 w-5 text-comercial-text-muted" />
                                </div>
                                <div>
                                    <p className="font-bold text-comercial-text text-sm">{invoiceData.totalInvoices} Facturas</p>
                                    <p className="text-xs text-comercial-text-muted">Total emitidas en el periodo</p>
                                    <span className="text-[10px] text-comercial-text-muted/70 mt-1 block">Hoy</span>
                                </div>
                            </div>
                            <div className="relative flex gap-4">
                                <div className="w-10 h-10 rounded-full bg-comercial-bg-inset border border-comercial-border-subtle flex items-center justify-center shrink-0 z-10">
                                    <DollarSign className="h-5 w-5 text-comercial-text-muted" />
                                </div>
                                <div>
                                    <p className="font-bold text-comercial-text text-sm">{paymentData.totalPayments} Recaudos</p>
                                    <p className="text-xs text-comercial-text-muted">Total pagos procesados hoy</p>
                                    <span className="text-[10px] text-comercial-text-muted/70 mt-1 block">Hoy</span>
                                </div>
                            </div>
                        </div>
                        <button
                            onClick={() => navigate("/dashboard/comercial/reportes")}
                            className="mt-6 pt-6 border-t border-comercial-border-subtle w-full text-comercial-accent-cyan text-sm font-bold flex items-center justify-center gap-1 hover:gap-2 transition-all"
                        >
                            Ver todo el historial
                            <ArrowRight className="h-4 w-4" />
                        </button>
                    </div>
                </div>
            </div>

            {/* Footer Stats Banner */}
            <div className="bg-comercial-text text-comercial-bg p-8 rounded-2xl flex flex-col md:flex-row items-center justify-between gap-6 overflow-hidden relative mt-8">
                <div className="relative z-10">
                    <h4 className="text-xl font-bold mb-1">Estado del Sistema</h4>
                    <p className="opacity-80 text-sm">Última sincronización: Hoy</p>
                </div>
                <div className="flex gap-8 relative z-10">
                    <div className="text-center">
                        <p className="opacity-80 text-xs uppercase tracking-widest mb-1">Backup</p>
                        <p className="font-bold text-green-400 flex items-center gap-1">
                            <Cloud className="h-4 w-4" />
                            Al día
                        </p>
                    </div>
                    <div className="text-center">
                        <p className="opacity-80 text-xs uppercase tracking-widest mb-1">Servidor</p>
                        <p className="font-bold flex items-center gap-1">
                            <Radio className="h-4 w-4" />
                            Operativo
                        </p>
                    </div>
                </div>
                {/* Decorative blob */}
                <div className="absolute right-0 top-0 h-full w-1/3 opacity-10 pointer-events-none text-comercial-bg">
                    <svg viewBox="0 0 200 200" xmlns="http://www.w3.org/2000/svg" className="h-full w-full">
                        <path d="M47.7,-64.1C61.4,-57.4,71.8,-42.1,76.5,-26C81.3,-9.9,80.4,7,74.7,21.9C69.1,36.9,58.7,49.9,45.7,59.3C32.7,68.7,17.2,74.5,1.2,72.9C-14.8,71.3,-31,62.3,-45.5,50.8C-60,39.3,-72.8,25.4,-77.2,9.3C-81.6,-6.8,-77.6,-25.1,-67,-39C-56.3,-52.8,-39.1,-62.3,-23.4,-67.8C-7.6,-73.2,6.7,-74.7,21.5,-71.4C36.3,-68.2,51.6,-60.2,47.7,-64.1Z" fill="currentColor" transform="translate(100 100)" />
                    </svg>
                </div>
            </div>
        </div>
    );
};

// --- Componentes Locales ---

function KpiCard({ title, value, subtitle, icon: Icon, color }: {
    title: string; value: string; subtitle: string; icon: React.ComponentType<{ className?: string }>;
    color: "primary" | "success" | "warning" | "info";
}) {
    const colorMap = {
        primary: "bg-comercial-accent-cyan/10 text-comercial-accent-cyan border-comercial-accent-cyan/20",
        success: "bg-green-500/10 text-green-500 border-green-500/20",
        warning: "bg-yellow-500/10 text-yellow-500 border-yellow-500/20",
        info: "bg-blue-500/10 text-blue-500 border-blue-500/20",
    };
    return (
        <div className="comercial-card p-6 border border-comercial-border-subtle bg-comercial-bg/50 shadow-sm rounded-xl hover:shadow-md transition-shadow">
            <div className="flex items-center justify-between mb-4">
                <div className={`h-10 w-10 rounded-lg border ${colorMap[color]} flex items-center justify-center`}>
                    <Icon className="h-5 w-5" />
                </div>
            </div>
            <p className="text-comercial-text-muted text-sm font-medium">{title}</p>
            <p className="text-3xl font-bold text-comercial-text mt-1 tracking-tight">{value}</p>
            <p className="text-comercial-text-muted/70 text-xs mt-2 italic">{subtitle}</p>
        </div>
    );
}

function BarFill({ pct, color }: { pct: number; color: string }) {
    const ref = useRef<HTMLDivElement>(null)
    useEffect(() => {
        if (ref.current) ref.current.style.width = `${pct}%`
    }, [pct])
    return <div ref={ref} className={`h-full ${color} rounded-full transition-all duration-500`} />
}

function StatusRow({ label, value, pct, barPct, color, textColor }: {
    label: string; value: number; pct: string; barPct: number; color: string; textColor: string;
}) {
    return (
        <div>
            <div className="flex justify-between items-end mb-2">
                <span className="text-sm font-semibold text-comercial-text">{label}</span>
                <span className={`text-sm font-bold ${textColor}`}>
                    {value.toLocaleString("es-CO")} ({pct}%)
                </span>
            </div>
            <div className="w-full h-3 bg-comercial-bg-inset rounded-full overflow-hidden border border-comercial-border-subtle/50">
                <BarFill pct={barPct} color={color} />
            </div>
        </div>
    );
}
