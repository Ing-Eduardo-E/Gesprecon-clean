/**
 * ProcesoDetailPage
 * Muestra el detalle de un proceso de contratación: datos generales,
 * estado, CDP vinculado y documentos generados.
 */

import { useState } from 'react';
import { useParams, useNavigate, useSearchParams } from 'react-router-dom';
import { useQuery } from '@tanstack/react-query';
import { format } from 'date-fns';
import { es } from 'date-fns/locale';
import {
    ArrowLeft,
    FileText,
    Eye,
    ExternalLink,
    Loader2,
    AlertCircle,
    ClipboardList,
    DollarSign,
    Calendar,
    User,
    Tag,
    X,
    Sparkles,
} from 'lucide-react';
import { Button } from '@/components/ui/button';
import { Badge } from '@/components/ui/badge';
import { Tabs, TabsContent, TabsList, TabsTrigger } from '@/components/ui/tabs';
import { procesoService } from '../../services/procesoService';
import { IACompletarEstudioModal } from '../components/IACompletarEstudioModal';

// ─────────────────────────────────────────────────────────────────────────────
// Helpers
// ─────────────────────────────────────────────────────────────────────────────

const formatDate = (dateString: string | null | undefined) => {
    if (!dateString) return '—';
    try { return format(new Date(dateString), 'dd/MM/yyyy HH:mm', { locale: es }); }
    catch { return dateString; }
};

const formatMoney = (value: string | null | undefined) => {
    if (!value) return '—';
    const num = parseFloat(value);
    return isNaN(num) ? value : new Intl.NumberFormat('es-CO', { style: 'currency', currency: 'COP', maximumFractionDigits: 2 }).format(num);
};

const estadoColor = (estado: string): 'default' | 'secondary' | 'destructive' | 'outline' => {
    const e = estado?.toLowerCase() ?? '';
    if (e.includes('borrador')) return 'secondary';
    if (e.includes('adjudicado')) return 'default';
    if (e.includes('cancel')) return 'destructive';
    if (e.includes('term') || e.includes('liq')) return 'default';
    return 'outline';
};

// ─────────────────────────────────────────────────────────────────────────────
// Componente
// ─────────────────────────────────────────────────────────────────────────────

// ─────────────────────────────────────────────────────────────────────────────
// Modal de vista previa de documento
// ─────────────────────────────────────────────────────────────────────────────

function DocumentoPreviewModal({
    documentoId,
    titulo,
    onClose,
}: { documentoId: number; titulo: string; onClose: () => void }) {
    const { data: html, isLoading, error } = useQuery({
        queryKey: ['contratacion', 'documento_preview', documentoId],
        queryFn: () => procesoService.previewDocumento(documentoId),
        staleTime: 5 * 60 * 1000,
    });

    return (
        <div className="fixed inset-0 z-50 flex flex-col bg-background">
            {/* Header */}
            <div className="flex items-center justify-between px-4 py-3 border-b bg-white dark:bg-slate-900 shadow-sm flex-shrink-0">
                <div className="flex items-center gap-2">
                    <FileText className="h-5 w-5 text-teal-600" />
                    <span className="font-semibold text-sm">{titulo}</span>
                </div>
                <Button variant="ghost" size="sm" onClick={onClose}>
                    <X className="h-4 w-4" />
                    <span className="ml-1">Cerrar</span>
                </Button>
            </div>

            {/* Contenido */}
            <div className="flex-1 overflow-auto bg-gray-100 dark:bg-slate-800 p-4">
                {isLoading && (
                    <div className="flex items-center justify-center h-full">
                        <Loader2 className="h-8 w-8 animate-spin text-primary" />
                    </div>
                )}
                {error && (
                    <div className="flex flex-col items-center justify-center h-full text-destructive gap-3">
                        <AlertCircle className="h-10 w-10" />
                        <p>Error al cargar el documento. Verifica que el backend esté corriendo.</p>
                    </div>
                )}
                {html && (
                    <div className="max-w-4xl mx-auto bg-white shadow-lg">
                        <iframe
                            srcDoc={html}
                            className="w-full min-h-[calc(100vh-120px)] border-0"
                            title={titulo}
                            sandbox="allow-same-origin"
                        />
                    </div>
                )}
            </div>
        </div>
    );
}

// ─────────────────────────────────────────────────────────────────────────────
// Componente principal
// ─────────────────────────────────────────────────────────────────────────────

export function ProcesoDetailPage() {
    const { id } = useParams<{ id: string }>();
    const navigate = useNavigate();
    const [searchParams] = useSearchParams();
    const defaultTab = searchParams.get('tab') ?? 'general';
    const procesoId = id ? parseInt(id, 10) : null;

    // Estado para vista previa de documento
    const [previewDoc, setPreviewDoc] = useState<{ id: number; titulo: string } | null>(null);
    // Estado para modal de IA
    const [showIAModal, setShowIAModal] = useState(false);

    // Proceso
    const { data: proceso, isLoading, error } = useQuery({
        queryKey: ['contratacion', 'proceso', procesoId],
        queryFn: () => procesoService.getProceso(procesoId!),
        enabled: !!procesoId,
    });

    // Documentos
    const { data: documentos = [], isLoading: loadingDocs, refetch: refetchDocs } = useQuery({
        queryKey: ['contratacion', 'proceso_documentos', procesoId],
        queryFn: () => procesoService.getDocumentosProceso(procesoId!),
        enabled: !!procesoId,
        retry: 1,
    });

    // Estudio Previo (para IA)
    const { data: estudiosPrevios = [] } = useQuery({
        queryKey: ['contratacion', 'estudios_previos', procesoId],
        queryFn: () => procesoService.getEstudiosPreviosByProceso(procesoId!),
        enabled: !!procesoId,
    });
    const estudioId = estudiosPrevios.length > 0 ? estudiosPrevios[0].id as number : null;
    const tieneEstudioPrevio = estudioId !== null;

    // ── Loading / Error ──────────────────────────────────────────────────────

    // Modal de preview (full-screen, fuera del flujo normal)
    if (previewDoc) {
        return (
            <DocumentoPreviewModal
                documentoId={previewDoc.id}
                titulo={previewDoc.titulo}
                onClose={() => setPreviewDoc(null)}
            />
        );
    }

    // Modal de IA (overlay sobre el contenido)
    const iaModal = showIAModal && estudioId && procesoId ? (
        <IACompletarEstudioModal
            estudioId={estudioId}
            procesoId={procesoId}
            onClose={() => setShowIAModal(false)}
            onSuccess={() => {
                setShowIAModal(false);
                refetchDocs();
            }}
        />
    ) : null;

    if (isLoading) {
        return (
            <div className="flex items-center justify-center min-h-[400px]">
                <Loader2 className="h-8 w-8 animate-spin text-primary" />
            </div>
        );
    }

    if (error || !proceso) {
        return (
            <div className="container mx-auto py-6">
                <div className="flex flex-col items-center justify-center py-16 text-destructive gap-3">
                    <AlertCircle className="h-12 w-12" />
                    <p className="text-lg font-medium">No se pudo cargar el proceso</p>
                    <Button variant="outline" onClick={() => navigate('/dashboard/contratacion/procesos')}>
                        <ArrowLeft className="h-4 w-4 mr-2" /> Volver a procesos
                    </Button>
                </div>
            </div>
        );
    }

    // ── Render ───────────────────────────────────────────────────────────────
    return (
        <div className="container mx-auto py-6 space-y-6">
            {/* Modal de IA (overlay) */}
            {iaModal}
            {/* Header */}
            <div className="flex items-start gap-4">
                <Button
                    variant="ghost"
                    size="sm"
                    onClick={() => navigate('/dashboard/contratacion/procesos')}
                    className="mt-1"
                >
                    <ArrowLeft className="h-4 w-4 mr-1" /> Procesos
                </Button>
                <div className="flex-1">
                    <div className="flex items-center gap-3 flex-wrap">
                        <h1 className="text-2xl font-bold">
                            {proceso.numero_proceso ?? 'Borrador'}
                        </h1>
                        <Badge variant={estadoColor(proceso.estado)}>
                            {proceso.estado_display ?? proceso.estado}
                        </Badge>
                        {proceso.publicado_sec && (
                            <Badge variant="outline" className="text-blue-600 border-blue-300">
                                SEC: {proceso.numero_publicacion_sec}
                            </Badge>
                        )}
                    </div>
                    <p className="text-muted-foreground mt-1 text-sm max-w-3xl">
                        {proceso.objeto_contrato}
                    </p>
                </div>
            </div>

            {/* Tabs */}
            <Tabs defaultValue={defaultTab}>
                <TabsList>
                    <TabsTrigger value="general">
                        <ClipboardList className="h-4 w-4 mr-2" />
                        General
                    </TabsTrigger>
                    <TabsTrigger value="documentos">
                        <FileText className="h-4 w-4 mr-2" />
                        Documentos
                        {documentos.length > 0 && (
                            <span className="ml-1.5 rounded-full bg-primary text-primary-foreground text-xs px-1.5 py-0.5">
                                {documentos.length}
                            </span>
                        )}
                    </TabsTrigger>
                </TabsList>

                {/* ── Tab: General ── */}
                <TabsContent value="general" className="mt-4 space-y-4">
                    <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                        {/* Clasificación */}
                        <div className="border rounded-lg p-4 space-y-3">
                            <h3 className="font-semibold flex items-center gap-2 text-sm uppercase tracking-wide text-muted-foreground">
                                <Tag className="h-4 w-4" /> Clasificación
                            </h3>
                            <InfoRow label="Tipo de contrato" value={proceso.tipo_contratacion_display} />
                            <InfoRow label="Modalidad" value={proceso.modalidad_seleccion_display} />
                            <InfoRow label="Estado" value={proceso.estado_display} />
                        </div>

                        {/* CDP vinculado */}
                        <div className="border rounded-lg p-4 space-y-3">
                            <h3 className="font-semibold flex items-center gap-2 text-sm uppercase tracking-wide text-muted-foreground">
                                <DollarSign className="h-4 w-4" /> CDP Vinculado
                            </h3>
                            {proceso.cdp ? (
                                <>
                                    <InfoRow label="Número CDP" value={proceso.cdp_numero ?? String(proceso.cdp)} />
                                    <InfoRow label="Objeto del gasto" value={proceso.cdp_objeto} />
                                    <InfoRow label="Valor total CDP" value={formatMoney(proceso.cdp_valor)} />
                                </>
                            ) : (
                                <p className="text-sm text-muted-foreground">Sin CDP vinculado</p>
                            )}
                        </div>

                        {/* Fechas */}
                        <div className="border rounded-lg p-4 space-y-3">
                            <h3 className="font-semibold flex items-center gap-2 text-sm uppercase tracking-wide text-muted-foreground">
                                <Calendar className="h-4 w-4" /> Fechas
                            </h3>
                            <InfoRow label="Creación" value={formatDate(proceso.fecha_creacion)} />
                            <InfoRow label="Actualización" value={formatDate(proceso.fecha_actualizacion)} />
                            <InfoRow label="Publicación" value={formatDate(proceso.fecha_publicacion)} />
                            <InfoRow label="Adjudicación" value={formatDate(proceso.fecha_adjudicacion)} />
                        </div>

                        {/* Auditoría */}
                        <div className="border rounded-lg p-4 space-y-3">
                            <h3 className="font-semibold flex items-center gap-2 text-sm uppercase tracking-wide text-muted-foreground">
                                <User className="h-4 w-4" /> Auditoría
                            </h3>
                            <InfoRow label="Creado por" value={proceso.creado_por_nombre ?? '—'} />
                            <InfoRow label="Actualizado por" value={proceso.actualizado_por_nombre ?? '—'} />
                            {proceso.valor_presupuesto && (
                                <InfoRow label="Valor presupuesto" value={formatMoney(proceso.valor_presupuesto)} />
                            )}
                        </div>
                    </div>

                    {/* Descripción */}
                    {proceso.descripcion && (
                        <div className="border rounded-lg p-4">
                            <h3 className="font-semibold text-sm uppercase tracking-wide text-muted-foreground mb-2">
                                Descripción
                            </h3>
                            <p className="text-sm whitespace-pre-wrap">{proceso.descripcion}</p>
                        </div>
                    )}
                </TabsContent>

                {/* ── Tab: Documentos ── */}
                <TabsContent value="documentos" className="mt-4 space-y-3">
                    {/* Botón Completar con IA (solo si hay Estudio Previo) */}
                    {tieneEstudioPrevio && (
                        <div className="flex items-center justify-between rounded-lg border border-violet-200 dark:border-violet-800 bg-violet-50 dark:bg-violet-950/20 px-4 py-3">
                            <div>
                                <p className="text-sm font-medium text-violet-900 dark:text-violet-200">
                                    Asistente IA para Estudio Previo
                                </p>
                                <p className="text-xs text-violet-700 dark:text-violet-400">
                                    Gemini puede completar automáticamente los campos vacíos del estudio previo
                                </p>
                            </div>
                            <Button
                                size="sm"
                                onClick={() => setShowIAModal(true)}
                                className="bg-violet-600 hover:bg-violet-700 text-white flex-shrink-0"
                            >
                                <Sparkles className="h-4 w-4 mr-2" />
                                Completar con IA
                            </Button>
                        </div>
                    )}

                    {loadingDocs ? (
                        <div className="flex items-center justify-center py-12">
                            <Loader2 className="h-6 w-6 animate-spin text-primary" />
                        </div>
                    ) : documentos.length === 0 ? (
                        <div className="flex flex-col items-center justify-center py-16 text-muted-foreground gap-3">
                            <FileText className="h-12 w-12 opacity-40" />
                            <p>No hay documentos generados para este proceso</p>
                        </div>
                    ) : (
                        <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
                            {documentos.map(doc => (
                                <div
                                    key={doc.id}
                                    className="border rounded-lg p-4 flex items-start gap-3 hover:bg-muted/30 transition-colors"
                                >
                                    <FileText className="h-8 w-8 text-teal-600 flex-shrink-0 mt-0.5" />
                                    <div className="flex-1 min-w-0">
                                        <p className="font-medium text-sm truncate">
                                            {doc.tipo_documento_display ?? doc.tipo_documento}
                                        </p>
                                        <p className="text-xs text-muted-foreground mt-0.5">
                                            {formatDate(doc.fecha_creacion)}
                                            {doc.generado_automaticamente && (
                                                <span className="ml-2 text-teal-600">· Auto-generado</span>
                                            )}
                                        </p>
                                    </div>
                                    <div className="flex-shrink-0 flex gap-1">
                                        {/* Vista previa HTML (siempre disponible si hay plantilla) */}
                                        <Button
                                            variant="outline"
                                            size="sm"
                                            onClick={() => setPreviewDoc({
                                                id: doc.id,
                                                titulo: doc.tipo_documento_display ?? doc.tipo_documento,
                                            })}
                                            title="Vista previa"
                                        >
                                            <Eye className="h-4 w-4" />
                                        </Button>
                                        {doc.archivo_url && (
                                            <a
                                                href={doc.archivo_url}
                                                target="_blank"
                                                rel="noopener noreferrer"
                                            >
                                                <Button variant="ghost" size="sm" title="Descargar">
                                                    <ExternalLink className="h-4 w-4" />
                                                </Button>
                                            </a>
                                        )}
                                    </div>
                                </div>
                            ))}
                        </div>
                    )}
                </TabsContent>
            </Tabs>
        </div>
    );
}

// ─────────────────────────────────────────────────────────────────────────────
// Helpers de render
// ─────────────────────────────────────────────────────────────────────────────

function InfoRow({ label, value }: { label: string; value: string | null | undefined }) {
    return (
        <div className="flex items-start justify-between gap-2 text-sm">
            <span className="text-muted-foreground flex-shrink-0">{label}</span>
            <span className="font-medium text-right">{value ?? '—'}</span>
        </div>
    );
}
