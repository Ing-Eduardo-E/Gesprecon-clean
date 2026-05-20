/**
 * IACompletarEstudioModal
 * Modal que permite completar automáticamente un Estudio Previo
 * usando Google Gemini AI.
 *
 * Flujo:
 * 1. Abre → llama al endpoint completar_con_ia → muestra sugerencias editables
 * 2. Usuario revisa / edita cada campo
 * 3. Confirma → PATCH estudio + regenera documento
 */

import { useState } from 'react';
import { useMutation, useQueryClient } from '@tanstack/react-query';
import {
    Loader2,
    Sparkles,
    AlertCircle,
    CheckCircle2,
    X,
    ChevronDown,
    ChevronUp,
} from 'lucide-react';
import { Button } from '@/components/ui/button';
import { procesoService } from '../../services/procesoService';

// ─────────────────────────────────────────────────────────────────────────────
// Tipos
// ─────────────────────────────────────────────────────────────────────────────

interface Sugerencias {
    justificacion_tecnica: string;
    justificacion_legal: string;
    justificacion_economica: string;
    especificaciones_tecnicas: string;
    criterios_evaluacion: string;
    descripcion_necesidad: string;
    analisis_mercado: string;
    justificacion_plazo: string;
    forma_pago: string;
    plazo_dias: number;
    obligaciones_contratista: string[];
    obligaciones_contratante: string[];
    requisitos_juridicos: string;
    requisitos_tecnicos: string;
    requisitos_financieros: string;
}

interface IACompletarEstudioModalProps {
    estudioId: number;
    procesoId: number;
    onClose: () => void;
    onSuccess: () => void;
}

// ─────────────────────────────────────────────────────────────────────────────
// Helpers
// ─────────────────────────────────────────────────────────────────────────────

function ExpandibleField({
    label,
    value,
    onChange,
    rows = 4,
}: {
    label: string;
    value: string;
    onChange: (v: string) => void;
    rows?: number;
}) {
    const [expanded, setExpanded] = useState(false);

    return (
        <div className="border rounded-lg overflow-hidden">
            <button
                type="button"
                onClick={() => setExpanded(!expanded)}
                className="w-full flex items-center justify-between px-3 py-2 bg-muted/30 hover:bg-muted/50 transition-colors text-sm font-medium text-left"
            >
                <span>{label}</span>
                {expanded ? (
                    <ChevronUp className="h-4 w-4 flex-shrink-0" />
                ) : (
                    <ChevronDown className="h-4 w-4 flex-shrink-0" />
                )}
            </button>
            {expanded && (
                <div className="p-3">
                    <textarea
                        className="w-full text-sm border rounded p-2 resize-y bg-background focus:outline-none focus:ring-1 focus:ring-primary"
                        rows={rows}
                        value={value}
                        onChange={(e) => onChange(e.target.value)}
                    />
                </div>
            )}
            {!expanded && value && (
                <p className="px-3 py-1.5 text-xs text-muted-foreground line-clamp-2 bg-background">
                    {value}
                </p>
            )}
        </div>
    );
}

function ListaField({
    label,
    items,
    onChange,
}: {
    label: string;
    items: string[];
    onChange: (v: string[]) => void;
}) {
    const [expanded, setExpanded] = useState(false);
    const textoPlano = items.join('\n');

    return (
        <div className="border rounded-lg overflow-hidden">
            <button
                type="button"
                onClick={() => setExpanded(!expanded)}
                className="w-full flex items-center justify-between px-3 py-2 bg-muted/30 hover:bg-muted/50 transition-colors text-sm font-medium text-left"
            >
                <span>
                    {label}{' '}
                    <span className="font-normal text-muted-foreground">
                        ({items.length} ítems)
                    </span>
                </span>
                {expanded ? (
                    <ChevronUp className="h-4 w-4 flex-shrink-0" />
                ) : (
                    <ChevronDown className="h-4 w-4 flex-shrink-0" />
                )}
            </button>
            {expanded && (
                <div className="p-3 space-y-1">
                    <p className="text-xs text-muted-foreground mb-1">
                        Una obligación por línea
                    </p>
                    <textarea
                        className="w-full text-sm border rounded p-2 resize-y bg-background focus:outline-none focus:ring-1 focus:ring-primary"
                        rows={6}
                        value={textoPlano}
                        onChange={(e) =>
                            onChange(
                                e.target.value
                                    .split('\n')
                                    .filter((l) => l.trim())
                            )
                        }
                    />
                </div>
            )}
            {!expanded && items.length > 0 && (
                <ul className="px-4 py-1.5 text-xs text-muted-foreground list-disc list-inside bg-background">
                    {items.slice(0, 3).map((item, i) => (
                        <li key={i} className="truncate">
                            {item}
                        </li>
                    ))}
                    {items.length > 3 && (
                        <li className="text-muted-foreground/60">
                            +{items.length - 3} más...
                        </li>
                    )}
                </ul>
            )}
        </div>
    );
}

// ─────────────────────────────────────────────────────────────────────────────
// Componente principal
// ─────────────────────────────────────────────────────────────────────────────

export function IACompletarEstudioModal({
    estudioId,
    procesoId,
    onClose,
    onSuccess,
}: IACompletarEstudioModalProps) {
    const queryClient = useQueryClient();

    // Estados del flujo
    type Fase = 'cargando' | 'revisar' | 'guardando' | 'ok' | 'error';
    const [fase, setFase] = useState<Fase>('cargando');
    const [errorMsg, setErrorMsg] = useState('');
    const [sugerencias, setSugerencias] = useState<Sugerencias | null>(null);

    // ── Llamar a la IA al montar ─────────────────────────────────────────────
    const iaMutation = useMutation({
        mutationFn: () => procesoService.completarConIA(estudioId),
        onSuccess: (data) => {
            if (data.success) {
                setSugerencias(data.sugerencias as Sugerencias);
                setFase('revisar');
            } else {
                setErrorMsg((data as { error?: string }).error ?? 'Error desconocido');
                setFase('error');
            }
        },
        onError: (err: Error) => {
            const msg =
                err?.response?.data?.error ??
                err?.message ??
                'Error al conectar con la IA';
            setErrorMsg(msg);
            setFase('error');
        },
    });

    // Llamar la IA al montar el componente
    const [iaIniciada, setIaIniciada] = useState(false);
    if (!iaIniciada) {
        setIaIniciada(true);
        iaMutation.mutate();
    }

    // ── Confirmar y guardar ──────────────────────────────────────────────────
    const guardarMutation = useMutation({
        mutationFn: async () => {
            if (!sugerencias) return;
            setFase('guardando');

            // 1. PATCH estudio previo
            await procesoService.patchEstudio(estudioId, {
                justificacion_tecnica: sugerencias.justificacion_tecnica,
                justificacion_legal: sugerencias.justificacion_legal,
                justificacion_economica: sugerencias.justificacion_economica,
                especificaciones_tecnicas: sugerencias.especificaciones_tecnicas,
                criterios_evaluacion: sugerencias.criterios_evaluacion,
                analisis_mercado: sugerencias.analisis_mercado,
                justificacion_plazo: sugerencias.justificacion_plazo,
                forma_pago: sugerencias.forma_pago,
                plazo_dias: sugerencias.plazo_dias || null,
                obligaciones_contratista: sugerencias.obligaciones_contratista,
                obligaciones_contratante: sugerencias.obligaciones_contratante,
                requisitos_juridicos: sugerencias.requisitos_juridicos,
                requisitos_tecnicos: sugerencias.requisitos_tecnicos,
                requisitos_financieros: sugerencias.requisitos_financieros,
            });

            // 2. Regenerar documento con el contenido actualizado
            await procesoService.regenerarDocumento(procesoId, estudioId);
        },
        onSuccess: () => {
            // Invalidar cache de documentos para que se recarguen
            queryClient.invalidateQueries({
                queryKey: ['contratacion', 'proceso_documentos', procesoId],
            });
            setFase('ok');
        },
        onError: (err: Error) => {
            const msg =
                err?.response?.data?.error ??
                err?.message ??
                'Error al guardar los cambios';
            setErrorMsg(msg);
            setFase('error');
        },
    });

    // ─────────────────────────────────────────────────────────────────────────
    // Render por fase
    // ─────────────────────────────────────────────────────────────────────────

    return (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/60">
            <div className="bg-background rounded-xl shadow-xl w-full max-w-3xl max-h-[90vh] flex flex-col mx-4">
                {/* Header */}
                <div className="flex items-center justify-between px-5 py-4 border-b flex-shrink-0">
                    <div className="flex items-center gap-2">
                        <Sparkles className="h-5 w-5 text-violet-500" />
                        <h2 className="font-semibold text-base">
                            Completar con IA (Gemini)
                        </h2>
                    </div>
                    <Button
                        variant="ghost"
                        size="sm"
                        onClick={onClose}
                        disabled={fase === 'cargando' || fase === 'guardando'}
                    >
                        <X className="h-4 w-4" />
                    </Button>
                </div>

                {/* Body */}
                <div className="flex-1 overflow-y-auto p-5">
                    {/* ── Cargando IA ── */}
                    {fase === 'cargando' && (
                        <div className="flex flex-col items-center justify-center py-16 gap-4">
                            <Loader2 className="h-10 w-10 animate-spin text-violet-500" />
                            <p className="text-muted-foreground text-sm">
                                Consultando a Gemini AI… esto puede tardar unos
                                segundos
                            </p>
                        </div>
                    )}

                    {/* ── Error ── */}
                    {fase === 'error' && (
                        <div className="flex flex-col items-center justify-center py-12 gap-4 text-destructive">
                            <AlertCircle className="h-12 w-12" />
                            <p className="font-medium">
                                No se pudo generar el contenido
                            </p>
                            <p className="text-sm text-center max-w-md">
                                {errorMsg}
                            </p>
                        </div>
                    )}

                    {/* ── Éxito guardado ── */}
                    {fase === 'ok' && (
                        <div className="flex flex-col items-center justify-center py-12 gap-4 text-green-600">
                            <CheckCircle2 className="h-12 w-12" />
                            <p className="font-medium text-lg">
                                ¡Estudio Previo actualizado!
                            </p>
                            <p className="text-sm text-muted-foreground text-center max-w-md">
                                El contenido fue guardado y el documento fue
                                regenerado. Puedes cerrarlo y ver la vista
                                previa.
                            </p>
                        </div>
                    )}

                    {/* ── Guardando ── */}
                    {fase === 'guardando' && (
                        <div className="flex flex-col items-center justify-center py-16 gap-4">
                            <Loader2 className="h-10 w-10 animate-spin text-primary" />
                            <p className="text-muted-foreground text-sm">
                                Guardando y regenerando documento…
                            </p>
                        </div>
                    )}

                    {/* ── Revisar campos ── */}
                    {fase === 'revisar' && sugerencias && (
                        <div className="space-y-3">
                            <div className="rounded-lg bg-violet-50 dark:bg-violet-950/20 border border-violet-200 dark:border-violet-800 p-3 text-sm text-violet-800 dark:text-violet-300">
                                <strong>Revisa y edita</strong> el contenido
                                sugerido por la IA antes de confirmar. Haz clic
                                en cada sección para expandirla.
                            </div>

                            {/* Justificaciones */}
                            <h3 className="text-xs font-semibold uppercase tracking-wide text-muted-foreground pt-2">
                                Justificaciones
                            </h3>
                            <ExpandibleField
                                label="Justificación Técnica"
                                value={sugerencias.justificacion_tecnica}
                                onChange={(v) =>
                                    setSugerencias({
                                        ...sugerencias,
                                        justificacion_tecnica: v,
                                    })
                                }
                                rows={6}
                            />
                            <ExpandibleField
                                label="Justificación Legal"
                                value={sugerencias.justificacion_legal}
                                onChange={(v) =>
                                    setSugerencias({
                                        ...sugerencias,
                                        justificacion_legal: v,
                                    })
                                }
                                rows={5}
                            />
                            <ExpandibleField
                                label="Justificación Económica"
                                value={sugerencias.justificacion_economica}
                                onChange={(v) =>
                                    setSugerencias({
                                        ...sugerencias,
                                        justificacion_economica: v,
                                    })
                                }
                                rows={5}
                            />

                            {/* Especificaciones */}
                            <h3 className="text-xs font-semibold uppercase tracking-wide text-muted-foreground pt-2">
                                Especificaciones y Evaluación
                            </h3>
                            <ExpandibleField
                                label="Especificaciones Técnicas"
                                value={sugerencias.especificaciones_tecnicas}
                                onChange={(v) =>
                                    setSugerencias({
                                        ...sugerencias,
                                        especificaciones_tecnicas: v,
                                    })
                                }
                            />
                            <ExpandibleField
                                label="Criterios de Evaluación"
                                value={sugerencias.criterios_evaluacion}
                                onChange={(v) =>
                                    setSugerencias({
                                        ...sugerencias,
                                        criterios_evaluacion: v,
                                    })
                                }
                            />
                            <ExpandibleField
                                label="Análisis de Mercado"
                                value={sugerencias.analisis_mercado}
                                onChange={(v) =>
                                    setSugerencias({
                                        ...sugerencias,
                                        analisis_mercado: v,
                                    })
                                }
                            />

                            {/* Condiciones */}
                            <h3 className="text-xs font-semibold uppercase tracking-wide text-muted-foreground pt-2">
                                Condiciones Contractuales
                            </h3>
                            <div className="grid grid-cols-2 gap-3">
                                <div className="border rounded-lg p-3">
                                    <label className="text-xs font-medium block mb-1">
                                        Plazo (días)
                                    </label>
                                    <input
                                        type="number"
                                        className="w-full text-sm border rounded p-1.5 bg-background focus:outline-none focus:ring-1 focus:ring-primary"
                                        value={
                                            sugerencias.plazo_dias?.toString() ??
                                            ''
                                        }
                                        onChange={(e) =>
                                            setSugerencias({
                                                ...sugerencias,
                                                plazo_dias:
                                                    parseInt(
                                                        e.target.value
                                                    ) || 0,
                                            })
                                        }
                                    />
                                </div>
                                <div />
                            </div>
                            <ExpandibleField
                                label="Justificación del Plazo"
                                value={sugerencias.justificacion_plazo}
                                onChange={(v) =>
                                    setSugerencias({
                                        ...sugerencias,
                                        justificacion_plazo: v,
                                    })
                                }
                            />
                            <ExpandibleField
                                label="Forma de Pago"
                                value={sugerencias.forma_pago}
                                onChange={(v) =>
                                    setSugerencias({
                                        ...sugerencias,
                                        forma_pago: v,
                                    })
                                }
                            />

                            {/* Obligaciones */}
                            <h3 className="text-xs font-semibold uppercase tracking-wide text-muted-foreground pt-2">
                                Obligaciones
                            </h3>
                            <ListaField
                                label="Obligaciones del Contratista"
                                items={sugerencias.obligaciones_contratista}
                                onChange={(v) =>
                                    setSugerencias({
                                        ...sugerencias,
                                        obligaciones_contratista: v,
                                    })
                                }
                            />
                            <ListaField
                                label="Obligaciones del Contratante"
                                items={sugerencias.obligaciones_contratante}
                                onChange={(v) =>
                                    setSugerencias({
                                        ...sugerencias,
                                        obligaciones_contratante: v,
                                    })
                                }
                            />

                            {/* Requisitos habilitantes */}
                            <h3 className="text-xs font-semibold uppercase tracking-wide text-muted-foreground pt-2">
                                Requisitos Habilitantes
                            </h3>
                            <ExpandibleField
                                label="Requisitos Jurídicos"
                                value={sugerencias.requisitos_juridicos}
                                onChange={(v) =>
                                    setSugerencias({
                                        ...sugerencias,
                                        requisitos_juridicos: v,
                                    })
                                }
                            />
                            <ExpandibleField
                                label="Requisitos Técnicos"
                                value={sugerencias.requisitos_tecnicos}
                                onChange={(v) =>
                                    setSugerencias({
                                        ...sugerencias,
                                        requisitos_tecnicos: v,
                                    })
                                }
                            />
                            <ExpandibleField
                                label="Requisitos Financieros"
                                value={sugerencias.requisitos_financieros}
                                onChange={(v) =>
                                    setSugerencias({
                                        ...sugerencias,
                                        requisitos_financieros: v,
                                    })
                                }
                            />
                        </div>
                    )}
                </div>

                {/* Footer */}
                <div className="flex items-center justify-end gap-2 px-5 py-3 border-t flex-shrink-0">
                    {fase === 'ok' ? (
                        <Button onClick={onSuccess}>
                            <CheckCircle2 className="h-4 w-4 mr-2" />
                            Cerrar y ver documento
                        </Button>
                    ) : fase === 'revisar' ? (
                        <>
                            <Button
                                variant="outline"
                                onClick={onClose}
                                disabled={guardarMutation.isPending}
                            >
                                Cancelar
                            </Button>
                            <Button
                                onClick={() => guardarMutation.mutate()}
                                disabled={guardarMutation.isPending}
                                className="bg-violet-600 hover:bg-violet-700 text-white"
                            >
                                {guardarMutation.isPending ? (
                                    <>
                                        <Loader2 className="h-4 w-4 mr-2 animate-spin" />
                                        Guardando…
                                    </>
                                ) : (
                                    <>
                                        <CheckCircle2 className="h-4 w-4 mr-2" />
                                        Confirmar y guardar
                                    </>
                                )}
                            </Button>
                        </>
                    ) : fase === 'error' ? (
                        <Button variant="outline" onClick={onClose}>
                            Cerrar
                        </Button>
                    ) : null}
                </div>
            </div>
        </div>
    );
}
