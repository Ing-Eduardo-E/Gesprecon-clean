/**
 * BuscadorSecopModal
 *
 * Modal para consultar contratos de prestación de servicios (contratación directa)
 * publicados en SECOP II (datos.gov.co). Permite seleccionar un proceso real
 * para usar como base al pre-llenar las plantillas de documentos.
 */
import React, { useState, useCallback } from 'react';
import { useQuery } from '@tanstack/react-query';
import { formatISODate } from '@/utils/dateUtils';
import {
    Dialog,
    DialogContent,
    DialogHeader,
    DialogTitle,
    DialogDescription,
} from '@/components/ui/dialog';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Label } from '@/components/ui/label';
import { Badge } from '@/components/ui/badge';
import { Skeleton } from '@/components/ui/skeleton';
import {
    Search,
    ExternalLink,
    ChevronLeft,
    ChevronRight,
    CheckCircle2,
    AlertCircle,
    FileSearch,
    Building2,
    MapPin,
    Calendar,
    DollarSign,
    User,
} from 'lucide-react';
import { secopConsultaService } from '../../services/secopConsultaService';
import {
    type ContratoSecop,
    type SecopConsultaParams,
    mapearContratoSecopAPrellenado,
    type DatosPrellenadosDesdeSecop,
} from '../../types/secopConsulta.types';

// ── Catálogo de departamentos de Colombia ─────────────────────────────────────
const DEPARTAMENTOS = [
    'Amazonas', 'Antioquia', 'Arauca', 'Atlántico', 'Bolívar', 'Boyacá',
    'Caldas', 'Caquetá', 'Casanare', 'Cauca', 'Cesar', 'Chocó', 'Córdoba',
    'Cundinamarca', 'Distrito Capital de Bogotá', 'Guainía', 'Guaviare',
    'Huila', 'La Guajira', 'Magdalena', 'Meta', 'Nariño', 'Norte de Santander',
    'Putumayo', 'Quindío', 'Risaralda', 'San Andrés y Providencia', 'Santander',
    'Sucre', 'Tolima', 'Valle del Cauca', 'Vaupés', 'Vichada',
];

// ── Años disponibles ───────────────────────────────────────────────────────────
const ANIOS = Array.from({ length: 8 }, (_, i) => String(new Date().getFullYear() - i));

// ── Helpers ────────────────────────────────────────────────────────────────────
function formatearMoneda(valor: string | number): string {
    const num = typeof valor === 'string' ? parseFloat(valor) : valor;
    if (isNaN(num)) return '–';
    return new Intl.NumberFormat('es-CO', {
        style: 'currency',
        currency: 'COP',
        minimumFractionDigits: 2,
        maximumFractionDigits: 2,
    }).format(num);
}

function formatearFecha(iso: string): string {
    if (!iso) return '–';
    try {
        return formatISODate(iso, {
            year: 'numeric', month: '2-digit', day: '2-digit',
        });
    } catch {
        return iso.slice(0, 10);
    }
}

function colorEstado(estado: string): string {
    const mapa: Record<string, string> = {
        'En ejecución': 'bg-emerald-100 text-emerald-800 dark:bg-emerald-900/40 dark:text-emerald-300',
        'Cerrado': 'bg-slate-100 text-slate-700 dark:bg-slate-800 dark:text-slate-300',
        'Liquidado': 'bg-blue-100 text-blue-800 dark:bg-blue-900/40 dark:text-blue-300',
        'Modificado': 'bg-amber-100 text-amber-800 dark:bg-amber-900/40 dark:text-amber-300',
        'Cancelado': 'bg-red-100 text-red-800 dark:bg-red-900/40 dark:text-red-300',
        'Borrador': 'bg-gray-100 text-gray-600 dark:bg-gray-800 dark:text-gray-400',
        'Aprobado': 'bg-teal-100 text-teal-800 dark:bg-teal-900/40 dark:text-teal-300',
    };
    return mapa[estado] ?? 'bg-slate-100 text-slate-600 dark:bg-slate-700 dark:text-slate-300';
}

// ── Props ─────────────────────────────────────────────────────────────────────
interface BuscadorSecopModalProps {
    open: boolean;
    onOpenChange: (open: boolean) => void;
    /** Callback cuando el usuario selecciona un proceso para usar */
    onSeleccionar: (datos: DatosPrellenadosDesdeSecop, contratoOriginal: ContratoSecop) => void;
}

// ── Componente ────────────────────────────────────────────────────────────────
export const BuscadorSecopModal: React.FC<BuscadorSecopModalProps> = ({
    open,
    onOpenChange,
    onSeleccionar,
}) => {
    // Estado del formulario de búsqueda
    const [busqueda, setBusqueda] = useState('');
    const [departamento, setDepartamento] = useState('');
    const [entidad, setEntidad] = useState('');
    const [anio, setAnio] = useState('');
    const [page, setPage] = useState(1);

    // Parámetros activos (enviados al backend)
    const [paramsActivos, setParamsActivos] = useState<SecopConsultaParams>({
        page: 1,
        page_size: 8,
    });

    // Contrato seleccionado para previsualizar
    const [contratoSeleccionado, setContratoSeleccionado] = useState<ContratoSecop | null>(null);

    // Query al backend proxy
    const { data, isLoading, isError, isFetching } = useQuery({
        queryKey: ['secop', 'consulta', paramsActivos],
        queryFn: () => secopConsultaService.buscar(paramsActivos),
        enabled: open,
        staleTime: 5 * 60 * 1000,
        retry: 1,
    });

    const handleBuscar = useCallback(() => {
        const nuevosParams: SecopConsultaParams = {
            page: 1,
            page_size: 8,
        };
        if (busqueda.trim()) nuevosParams.q = busqueda.trim();
        if (departamento) nuevosParams.departamento = departamento;
        if (entidad.trim()) nuevosParams.entidad = entidad.trim();
        if (anio) nuevosParams.anio = anio;

        setParamsActivos(nuevosParams);
        setPage(1);
        setContratoSeleccionado(null);
    }, [busqueda, departamento, entidad, anio]);

    const handleKeyDown = (e: React.KeyboardEvent) => {
        if (e.key === 'Enter') handleBuscar();
    };

    const handleCambiarPagina = (nuevaPagina: number) => {
        setPage(nuevaPagina);
        setParamsActivos(prev => ({ ...prev, page: nuevaPagina }));
        setContratoSeleccionado(null);
    };

    const handleUsarContrato = () => {
        if (!contratoSeleccionado) return;
        const prellenado = mapearContratoSecopAPrellenado(contratoSeleccionado);
        onSeleccionar(prellenado, contratoSeleccionado);
        onOpenChange(false);
    };

    const handleReset = () => {
        setBusqueda('');
        setDepartamento('');
        setEntidad('');
        setAnio('');
        setPage(1);
        setParamsActivos({ page: 1, page_size: 8 });
        setContratoSeleccionado(null);
    };

    const totalPaginas = data?.total_pages ?? 1;
    const totalResultados = data?.count ?? 0;
    const resultados = data?.results ?? [];

    return (
        <Dialog open={open} onOpenChange={onOpenChange}>
            <DialogContent className="max-w-5xl w-full h-[90vh] flex flex-col gap-0 p-0 overflow-hidden">
                {/* ── Encabezado ── */}
                <DialogHeader className="px-6 py-4 border-b border-slate-200 dark:border-slate-700 shrink-0">
                    <div className="flex items-center gap-3">
                        <div className="flex items-center justify-center w-10 h-10 rounded-lg bg-teal-50 dark:bg-teal-900/30">
                            <FileSearch className="w-5 h-5 text-teal-600 dark:text-teal-400" />
                        </div>
                        <div>
                            <DialogTitle className="text-lg font-semibold text-slate-900 dark:text-white">
                                Buscar en SECOP II
                            </DialogTitle>
                            <DialogDescription className="text-sm text-slate-500 dark:text-slate-400">
                                Contratos de prestación de servicios · Contratación directa · datos.gov.co
                            </DialogDescription>
                        </div>
                    </div>
                </DialogHeader>

                {/* ── Filtros de búsqueda ── */}
                <div className="px-6 py-4 bg-slate-50 dark:bg-slate-800/50 border-b border-slate-200 dark:border-slate-700 shrink-0">
                    <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-3">
                        <div className="lg:col-span-2">
                            <Label className="text-xs text-slate-500 dark:text-slate-400 mb-1 block">
                                Objeto del contrato
                            </Label>
                            <div className="relative">
                                <Search className="absolute left-2.5 top-2.5 h-4 w-4 text-slate-400" />
                                <Input
                                    className="pl-8 bg-white dark:bg-slate-800 border-slate-300 dark:border-slate-600 text-sm"
                                    placeholder="Ej: servicios profesionales jurídicos…"
                                    value={busqueda}
                                    onChange={e => setBusqueda(e.target.value)}
                                    onKeyDown={handleKeyDown}
                                />
                            </div>
                        </div>

                        <div>
                            <Label className="text-xs text-slate-500 dark:text-slate-400 mb-1 block">
                                Departamento
                            </Label>
                            <select
                                aria-label="Filtrar por departamento"
                                className="w-full h-9 rounded-md border border-slate-300 dark:border-slate-600 bg-white dark:bg-slate-800 px-3 text-sm text-slate-900 dark:text-white focus:outline-none focus:ring-2 focus:ring-teal-500"
                                value={departamento}
                                onChange={e => setDepartamento(e.target.value)}
                            >
                                <option value="">Todos</option>
                                {DEPARTAMENTOS.map(dep => (
                                    <option key={dep} value={dep}>{dep}</option>
                                ))}
                            </select>
                        </div>

                        <div>
                            <Label className="text-xs text-slate-500 dark:text-slate-400 mb-1 block">
                                Año de firma
                            </Label>
                            <select
                                aria-label="Filtrar por año de firma"
                                className="w-full h-9 rounded-md border border-slate-300 dark:border-slate-600 bg-white dark:bg-slate-800 px-3 text-sm text-slate-900 dark:text-white focus:outline-none focus:ring-2 focus:ring-teal-500"
                                value={anio}
                                onChange={e => setAnio(e.target.value)}
                            >
                                <option value="">Todos los años</option>
                                {ANIOS.map(a => (
                                    <option key={a} value={a}>{a}</option>
                                ))}
                            </select>
                        </div>
                    </div>

                    <div className="flex items-center gap-3 mt-3">
                        <div className="flex-1">
                            <Input
                                className="bg-white dark:bg-slate-800 border-slate-300 dark:border-slate-600 text-sm"
                                placeholder="Nombre de la entidad (opcional)"
                                value={entidad}
                                onChange={e => setEntidad(e.target.value)}
                                onKeyDown={handleKeyDown}
                            />
                        </div>
                        <Button
                            onClick={handleBuscar}
                            className="bg-teal-600 hover:bg-teal-700 text-white shrink-0"
                            disabled={isLoading || isFetching}
                        >
                            <Search className="w-4 h-4 mr-2" />
                            Buscar
                        </Button>
                        <Button
                            variant="outline"
                            onClick={handleReset}
                            className="shrink-0 border-slate-300 dark:border-slate-600"
                        >
                            Limpiar
                        </Button>
                    </div>
                </div>

                {/* ── Área principal: lista + detalle ── */}
                <div className="flex flex-1 overflow-hidden divide-x divide-slate-200 dark:divide-slate-700">

                    {/* Lista de resultados */}
                    <div className="flex flex-col w-full lg:w-3/5 overflow-hidden">
                        {/* Contador */}
                        <div className="px-4 py-2 text-xs text-slate-500 dark:text-slate-400 bg-white dark:bg-slate-900 border-b border-slate-200 dark:border-slate-700 shrink-0">
                            {isLoading || isFetching ? (
                                'Consultando SECOP II…'
                            ) : isError ? (
                                <span className="text-red-500 flex items-center gap-1">
                                    <AlertCircle className="w-3 h-3" />
                                    No se pudo conectar con SECOP. Verifique la conexión.
                                </span>
                            ) : (
                                `${totalResultados.toLocaleString('es-CO')} contrato(s) encontrado(s)`
                            )}
                        </div>

                        {/* Lista scrolleable */}
                        <div className="flex-1 overflow-y-auto">
                            {(isLoading || isFetching) ? (
                                <div className="space-y-2 p-4">
                                    {Array.from({ length: 6 }).map((_, i) => (
                                        <Skeleton key={i} className="h-20 w-full rounded-lg" />
                                    ))}
                                </div>
                            ) : isError ? (
                                <div className="flex flex-col items-center justify-center h-full p-8 text-center">
                                    <AlertCircle className="w-12 h-12 text-red-400 mb-3" />
                                    <p className="text-slate-600 dark:text-slate-400 font-medium">
                                        Error al conectar con SECOP II
                                    </p>
                                    <p className="text-sm text-slate-400 mt-1">
                                        Verifique la conexión a internet y vuelva a intentarlo.
                                    </p>
                                </div>
                            ) : resultados.length === 0 ? (
                                <div className="flex flex-col items-center justify-center h-full p-8 text-center">
                                    <FileSearch className="w-12 h-12 text-slate-300 mb-3" />
                                    <p className="text-slate-600 dark:text-slate-400 font-medium">
                                        No se encontraron contratos
                                    </p>
                                    <p className="text-sm text-slate-400 mt-1">
                                        Intente con otros términos de búsqueda.
                                    </p>
                                </div>
                            ) : (
                                <ul className="divide-y divide-slate-100 dark:divide-slate-800">
                                    {resultados.map(contrato => (
                                        <li
                                            key={contrato.idContrato || contrato.procesoDeCompra}
                                            onClick={() => setContratoSeleccionado(contrato)}
                                            className={`
                                                cursor-pointer px-4 py-3 transition-colors
                                                hover:bg-teal-50 dark:hover:bg-teal-900/20
                                                ${contratoSeleccionado?.idContrato === contrato.idContrato
                                                    ? 'bg-teal-50 dark:bg-teal-900/30 border-l-2 border-l-teal-500'
                                                    : 'bg-white dark:bg-slate-900'
                                                }
                                            `}
                                        >
                                            <div className="flex items-start justify-between gap-2 mb-1">
                                                <p className="text-sm font-medium text-slate-800 dark:text-slate-100 line-clamp-2 flex-1">
                                                    {contrato.objetoContrato || '(Sin objeto)'}
                                                </p>
                                                <Badge className={`shrink-0 text-xs ${colorEstado(contrato.estadoContrato)}`}>
                                                    {contrato.estadoContrato}
                                                </Badge>
                                            </div>
                                            <div className="flex flex-wrap gap-x-4 gap-y-1 mt-1">
                                                <span className="text-xs text-slate-500 dark:text-slate-400 flex items-center gap-1">
                                                    <Building2 className="w-3 h-3" />
                                                    {contrato.nombreEntidad}
                                                </span>
                                                <span className="text-xs text-slate-500 dark:text-slate-400 flex items-center gap-1">
                                                    <MapPin className="w-3 h-3" />
                                                    {contrato.departamento}
                                                </span>
                                                <span className="text-xs text-slate-500 dark:text-slate-400 flex items-center gap-1">
                                                    <DollarSign className="w-3 h-3" />
                                                    {formatearMoneda(contrato.valorContrato)}
                                                </span>
                                                {contrato.fechaDeFirma && (
                                                    <span className="text-xs text-slate-400 flex items-center gap-1">
                                                        <Calendar className="w-3 h-3" />
                                                        {formatearFecha(contrato.fechaDeFirma)}
                                                    </span>
                                                )}
                                            </div>
                                        </li>
                                    ))}
                                </ul>
                            )}
                        </div>

                        {/* Paginación */}
                        {totalPaginas > 1 && (
                            <div className="flex items-center justify-between px-4 py-3 bg-white dark:bg-slate-900 border-t border-slate-200 dark:border-slate-700 shrink-0">
                                <Button
                                    variant="outline"
                                    size="sm"
                                    onClick={() => handleCambiarPagina(page - 1)}
                                    disabled={page <= 1 || isFetching}
                                    className="border-slate-300 dark:border-slate-600"
                                >
                                    <ChevronLeft className="w-4 h-4" />
                                </Button>
                                <span className="text-xs text-slate-500 dark:text-slate-400">
                                    Página {page} de {totalPaginas}
                                </span>
                                <Button
                                    variant="outline"
                                    size="sm"
                                    onClick={() => handleCambiarPagina(page + 1)}
                                    disabled={page >= totalPaginas || isFetching}
                                    className="border-slate-300 dark:border-slate-600"
                                >
                                    <ChevronRight className="w-4 h-4" />
                                </Button>
                            </div>
                        )}
                    </div>

                    {/* Panel de detalle del contrato seleccionado */}
                    <div className="hidden lg:flex lg:flex-col lg:w-2/5 overflow-hidden bg-white dark:bg-slate-900">
                        {!contratoSeleccionado ? (
                            <div className="flex flex-col items-center justify-center h-full p-8 text-center">
                                <FileSearch className="w-14 h-14 text-slate-200 dark:text-slate-700 mb-4" />
                                <p className="text-sm text-slate-400">
                                    Selecciona un contrato para ver sus detalles y usarlo como plantilla.
                                </p>
                            </div>
                        ) : (
                            <PanelDetalleContrato
                                contrato={contratoSeleccionado}
                                onUsar={handleUsarContrato}
                            />
                        )}
                    </div>
                </div>

                {/* ── Barra inferior móvil (cuando hay selección) ── */}
                {contratoSeleccionado && (
                    <div className="lg:hidden px-4 py-3 bg-white dark:bg-slate-900 border-t border-slate-200 dark:border-slate-700 shrink-0">
                        <Button
                            onClick={handleUsarContrato}
                            className="w-full bg-teal-600 hover:bg-teal-700 text-white"
                        >
                            <CheckCircle2 className="w-4 h-4 mr-2" />
                            Usar este proceso para mis plantillas
                        </Button>
                    </div>
                )}
            </DialogContent>
        </Dialog>
    );
};

// ── Sub-componente: Panel de Detalle ──────────────────────────────────────────
interface PanelDetalleContratoProps {
    contrato: ContratoSecop;
    onUsar: () => void;
}

function PanelDetalleContrato({ contrato, onUsar }: PanelDetalleContratoProps) {
    return (
        <div className="flex flex-col h-full">
            {/* Encabezado del panel */}
            <div className="px-5 py-4 border-b border-slate-100 dark:border-slate-800 shrink-0">
                <div className="flex items-start gap-2 mb-2">
                    <Badge className={`shrink-0 text-xs ${colorEstado(contrato.estadoContrato)}`}>
                        {contrato.estadoContrato}
                    </Badge>
                    {contrato.referenciaContrato && (
                        <span className="text-xs text-slate-400 font-mono">
                            {contrato.referenciaContrato}
                        </span>
                    )}
                </div>
                <p className="text-sm font-semibold text-slate-800 dark:text-slate-100 leading-snug">
                    {contrato.objetoContrato}
                </p>
            </div>

            {/* Campos de detalle */}
            <div className="flex-1 overflow-y-auto px-5 py-4 space-y-4 text-sm">
                <Campo label="Entidad" icon={<Building2 />} valor={contrato.nombreEntidad} />
                <Campo label="Departamento / Ciudad" icon={<MapPin />} valor={`${contrato.departamento}${contrato.ciudad ? ' · ' + contrato.ciudad : ''}`} />
                <Campo label="Valor del contrato" icon={<DollarSign />} valor={formatearMoneda(contrato.valorContrato)} highlight />
                <Campo label="Duración" icon={<Calendar />} valor={contrato.duracionContrato || '–'} />
                <Campo label="Fecha de firma" valor={formatearFecha(contrato.fechaDeFirma)} />
                <Campo label="Fecha inicio" valor={formatearFecha(contrato.fechaInicio)} />
                <Campo label="Fecha fin" valor={formatearFecha(contrato.fechaFin)} />
                <Campo label="Contratista" icon={<User />} valor={contrato.proveedorAdjudicado || '–'} />
                <Campo
                    label="Documento contratista"
                    valor={contrato.documentoProveedor
                        ? `${contrato.tipoDocProveedor} ${contrato.documentoProveedor}`
                        : '–'}
                />
                <Campo label="Ordenador del gasto" valor={contrato.ordenadorGasto || '–'} />
                <Campo label="Supervisor" valor={contrato.supervisor || '–'} />
                <Campo label="Proceso SECOP" valor={contrato.procesoDeCompra || '–'} mono />

                {contrato.urlProceso && (
                    <a
                        href={contrato.urlProceso}
                        target="_blank"
                        rel="noopener noreferrer"
                        className="inline-flex items-center gap-1.5 text-teal-600 dark:text-teal-400 hover:underline text-xs font-medium mt-2"
                    >
                        <ExternalLink className="w-3 h-3" />
                        Ver en portal SECOP II
                    </a>
                )}
            </div>

            {/* Botón de acción */}
            <div className="px-5 py-4 border-t border-slate-100 dark:border-slate-800 shrink-0">
                <Button
                    onClick={onUsar}
                    className="w-full bg-teal-600 hover:bg-teal-700 text-white"
                >
                    <CheckCircle2 className="w-4 h-4 mr-2" />
                    Usar este proceso para mis plantillas
                </Button>
                <p className="text-xs text-slate-400 dark:text-slate-500 text-center mt-2">
                    Se pre-llenará el objeto, contratista, valor y supervisor
                </p>
            </div>
        </div>
    );
}

// ── Componente auxiliar Campo ─────────────────────────────────────────────────
function Campo({
    label,
    valor,
    icon,
    highlight,
    mono,
}: {
    label: string;
    valor: string;
    icon?: React.ReactNode;
    highlight?: boolean;
    mono?: boolean;
}) {
    return (
        <div className="flex flex-col gap-0.5">
            <span className="text-xs text-slate-400 dark:text-slate-500 flex items-center gap-1">
                {icon && React.cloneElement(icon as React.ReactElement, { className: 'w-3 h-3' })}
                {label}
            </span>
            <span className={`
                text-sm
                ${highlight ? 'font-semibold text-teal-700 dark:text-teal-300' : 'text-slate-700 dark:text-slate-200'}
                ${mono ? 'font-mono text-xs' : ''}
            `}>
                {valor}
            </span>
        </div>
    );
}
