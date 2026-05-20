import React, { useState, useEffect } from 'react';
import { useQuery } from '@tanstack/react-query';
import { Dialog, DialogContent, DialogHeader, DialogTitle } from '@/components/ui/dialog';
import { Button } from '@/components/ui/button';
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select';
import { Textarea } from '@/components/ui/textarea';
import { Label } from '@/components/ui/label';
import { Badge } from '@/components/ui/badge';
import { Input } from '@/components/ui/input';
import {
    ChevronRight,
    FileSignature,
    Loader2,
    CheckCircle2,
    Circle,
    AlertCircle,
    Layers,
    ExternalLink,
    Sparkles,
    Copy,
} from 'lucide-react';
import type { DatosPrellenadosDesdeSecop } from '../../types/secopConsulta.types';
import { procesoService } from '../../services/procesoService';
import { DOCUMENTOS_POR_MODALIDAD } from '../../config/documentosModalidad';
import type { PlantillaProcesoResumen } from '../../types/procesoApi.types';
import type { ModalidadContratacion } from '../../types/proceso.types';

// Catálogos de selección
const TIPOS_CONTRATACION = [
    { value: 'PRESTACION_SERVICIOS', label: 'Prestación de Servicios' },
    { value: 'OBRA', label: 'Obra' },
    { value: 'SUMINISTRO', label: 'Suministro' },
    { value: 'CONSULTORIA', label: 'Consultoría' },
    { value: 'INTERADMINISTRATIVO', label: 'Interadministrativo' },
];

const MODALIDADES = [
    { value: 'CONTRATACION_DIRECTA', label: 'Contratación Directa' },
    { value: 'MINIMA_CUANTIA', label: 'Mínima Cuantía' },
    { value: 'LICITACION_PUBLICA', label: 'Licitación Pública' },
    { value: 'SELECCION_ABREVIADA', label: 'Selección Abreviada' },
    { value: 'CONCURSO_MERITOS', label: 'Concurso de Méritos' },
];

const STEPS = [
    { label: 'Origen', id: 0 },
    { label: 'Configuración', id: 1 },
    { label: 'Documentos', id: 2 },
    { label: 'Confirmar', id: 3 },
];

type OrigenTipo = 'nuevo' | 'plantilla' | 'proceso_anterior';

interface AsistenteProps {
    open: boolean;
    onOpenChange: (open: boolean) => void;
    cdpId: number | null;
    onSuccess: () => void;
    /** Datos pre-llenados desde una consulta al SECOP II (opcional) */
    datosSecopInicial?: DatosPrellenadosDesdeSecop | null;
}

export const AsistentePrecontractual: React.FC<AsistenteProps> = ({
    open,
    onOpenChange,
    cdpId,
    onSuccess,
    datosSecopInicial,
}) => {
    const [step, setStep] = useState(0);
    const [submitting, setSubmitting] = useState(false);
    const [error, setError] = useState<string | null>(null);

    // Paso 0 — origen
    const [origen, setOrigen] = useState<OrigenTipo>('nuevo');
    const [plantillaId, setPlantillaId] = useState<string>('');
    const [procesoBaseId, setProcesoBaseId] = useState<string>('');
    const [objetoOverride, setObjetoOverride] = useState<string>('');

    // Paso 1 — configuración
    const [formData, setFormData] = useState({
        tipoContratacion: '',
        modalidadSeleccion: '',
        descripcion: '',
        rolContratista: '',
    });

    // IA sugerencia
    const [iaSugeriendo, setIaSugeriendo] = useState(false);
    const [iaError, setIaError] = useState<string | null>(null);
    const [iaObligaciones, setIaObligaciones] = useState<string[]>([]);

    // Pre-llenar formData cuando se reciben datos del SECOP
    useEffect(() => {
        if (open && datosSecopInicial) {
            setFormData({
                tipoContratacion: 'PRESTACION_SERVICIOS',
                modalidadSeleccion: 'CONTRATACION_DIRECTA',
                descripcion: datosSecopInicial.objetoContrato,
                rolContratista: '',
            });
            // Saltar directamente al paso de configuración
            setStep(1);
        }
    }, [open, datosSecopInicial]);

    // Paso 2 — checklist (solo informativo; los ítems son de referencia)
    const [docsAceptados, setDocsAceptados] = useState<Set<string>>(new Set());

    // Plantillas disponibles (solo necesario en paso 0)
    const { data: plantillas = [] } = useQuery<PlantillaProcesoResumen[]>({
        queryKey: ['contratacion', 'plantillas'],
        queryFn: procesoService.getPlantillas,
        staleTime: 5 * 60 * 1000,
        enabled: open,
    });

    // Procesos recientes para clonación (solo necesario en paso 0)
    const { data: procesosRecientes } = useQuery({
        queryKey: ['contratacion', 'procesos', { page_size: 20, ordering: '-fecha_creacion' }],
        queryFn: () => procesoService.getProcesos({ page_size: 20, ordering: '-fecha_creacion' }),
        staleTime: 2 * 60 * 1000,
        enabled: open && origen === 'proceso_anterior',
    });
    const procesoBase = procesosRecientes?.results.find(p => p.id.toString() === procesoBaseId);

    // Documentos del checklist según modalidad seleccionada
    const configModalidad = DOCUMENTOS_POR_MODALIDAD.find(
        c => c.modalidad === (formData.modalidadSeleccion as ModalidadContratacion)
            && c.etapa === 'PRECONTRACTUAL'
    );
    const documentosChecklist = configModalidad?.documentos ?? [];

    // Plantilla seleccionada
    const plantillaSeleccionada = plantillas.find(p => p.id.toString() === plantillaId);

    // Rellena el formulario cuando se elige una plantilla
    const handleSeleccionarPlantilla = (id: string) => {
        setPlantillaId(id);
        const p = plantillas.find(pl => pl.id.toString() === id);
        if (p) {
            setFormData(f => ({
                ...f,
                tipoContratacion: p.tipo_contratacion,
                modalidadSeleccion: p.modalidad_seleccion,
                descripcion: p.objeto_template,
            }));
        }
    };

    const handleReset = () => {
        setStep(0);
        setOrigen('nuevo');
        setPlantillaId('');
        setFormData({ tipoContratacion: '', modalidadSeleccion: '', descripcion: '', rolContratista: '' });
        setDocsAceptados(new Set());
        setError(null);
        setSubmitting(false);
        setIaObligaciones([]);
        setIaError(null);
        setProcesoBaseId('');
        setObjetoOverride('');
    };

    const handleSugerirIA = async () => {
        if (!formData.tipoContratacion || !formData.rolContratista) return;
        setIaSugeriendo(true);
        setIaError(null);
        try {
            const result = await procesoService.sugerirObjetoObligaciones({
                tipo_contratacion: formData.tipoContratacion,
                rol_contratista: formData.rolContratista,
                contexto_breve: formData.descripcion,
            });
            setFormData(f => ({ ...f, descripcion: result.objeto }));
            setIaObligaciones(result.obligaciones_contratista);
        } catch {
            setIaError('No se pudo obtener sugerencia de IA. Intente más tarde.');
        } finally {
            setIaSugeriendo(false);
        }
    };

    const handleClose = (open: boolean) => {
        if (!open) handleReset();
        onOpenChange(open);
    };

    // Saltar paso 2 (checklist) para clonaciones — irrelevante si se hereda la config
    const handleNext = () => setStep(s => {
        const next = s + 1;
        if (next === 2 && origen === 'proceso_anterior') return 3;
        return Math.min(next, 3);
    });
    const handleBack = () => setStep(s => {
        const prev = s - 1;
        if (prev === 2 && origen === 'proceso_anterior') return 1;
        return Math.max(prev, 0);
    });

    const isStep1Valid = origen === 'proceso_anterior'
        ? !!procesoBaseId
        : !!formData.tipoContratacion && !!formData.modalidadSeleccion && !!formData.descripcion.trim();

    const handleSubmit = async () => {
        if (!cdpId) return;
        setSubmitting(true);
        setError(null);
        try {
            if (origen === 'proceso_anterior' && procesoBaseId) {
                const overrides = objetoOverride.trim()
                    ? { datos_proceso: { objeto_contrato: objetoOverride.trim() } }
                    : {};
                await procesoService.clonarProceso(parseInt(procesoBaseId, 10), cdpId, overrides, true);
            } else if (origen === 'plantilla' && plantillaId) {
                // Crear desde plantilla con posibles overrides del objeto
                await procesoService.crearDesdePlantilla(
                    parseInt(plantillaId, 10),
                    cdpId,
                    { datos_proceso: { objeto_contrato: formData.descripcion } },
                    true
                );
            } else {
                // Payload correcto para crear_desde_cdp
                await procesoService.crearDesdeCDP({
                    cdp_id: cdpId,
                    datos_proceso: {
                        tipo_contratacion: formData.tipoContratacion,
                        modalidad_seleccion: formData.modalidadSeleccion,
                        objeto_contrato: formData.descripcion,
                    },
                    datos_estudio: {},
                    generar_documentos: true,
                });
            }
            onSuccess();
            handleClose(false);
        } catch (e: unknown) {
            const msg =
                e?.response?.data?.error ||
                e?.response?.data?.detail ||
                'Error al crear el proceso. Verifique los datos e intente nuevamente.';
            setError(msg);
        } finally {
            setSubmitting(false);
        }
    };

    const toggleDocAceptado = (tipo: string) => {
        setDocsAceptados(prev => {
            const next = new Set(prev);
            if (next.has(tipo)) next.delete(tipo);
            else next.add(tipo);
            return next;
        });
    };

    return (
        <Dialog open={open} onOpenChange={handleClose}>
            <DialogContent className="sm:max-w-[720px] bg-white dark:bg-slate-900 border-none max-h-[90vh] overflow-y-auto">
                <DialogHeader className="border-b border-slate-200 dark:border-slate-800 pb-4">
                    <DialogTitle className="text-xl font-semibold text-slate-900 dark:text-white flex items-center gap-2">
                        <FileSignature className="h-5 w-5 text-teal-600" />
                        Asistente Precontractual
                    </DialogTitle>
                </DialogHeader>

                {/* Indicador de pasos */}
                <div className="flex items-center py-5">
                    {STEPS.map((s, i) => (
                        <React.Fragment key={s.id}>
                            <div className="flex items-center gap-1.5">
                                <div className={`h-7 w-7 rounded-full flex items-center justify-center text-xs font-bold transition-colors
                                    ${step === s.id
                                        ? 'bg-teal-600 text-white ring-2 ring-teal-300'
                                        : step > s.id
                                            ? 'bg-teal-100 text-teal-700'
                                            : 'border border-slate-300 text-slate-400'}`}>
                                    {step > s.id ? '✓' : s.id + 1}
                                </div>
                                <span className={`text-xs font-medium hidden sm:block ${
                                    step >= s.id ? 'text-teal-600' : 'text-slate-400'
                                }`}>{s.label}</span>
                            </div>
                            {i < STEPS.length - 1 && (
                                <div className={`flex-1 h-0.5 mx-2 transition-colors ${
                                    step > s.id ? 'bg-teal-400' : 'bg-slate-200 dark:bg-slate-700'
                                }`} />
                            )}
                        </React.Fragment>
                    ))}
                </div>

                {/* PASO 0 — Origen del proceso */}
                {step === 0 && (
                    <div className="space-y-4">
                        <div className="bg-slate-50 dark:bg-slate-800/50 p-4 rounded-lg border border-slate-200 dark:border-slate-800">
                            <span className="text-xs font-semibold text-slate-500 uppercase tracking-wider">CDP Seleccionado</span>
                            <p className="text-lg font-bold text-teal-600 mt-1">CDP #{cdpId}</p>
                        </div>

                        <p className="text-sm text-slate-600 dark:text-slate-300">
                            ¿Cómo desea iniciar este proceso contractual?
                        </p>

                        <div className="grid grid-cols-1 gap-3">
                            {/* Opción: desde cero */}
                            <button
                                type="button"
                                onClick={() => { setOrigen('nuevo'); setPlantillaId(''); }}
                                className={`p-4 rounded-lg border-2 text-left transition-all ${
                                    origen === 'nuevo'
                                        ? 'border-teal-500 bg-teal-50 dark:bg-teal-900/20'
                                        : 'border-slate-200 dark:border-slate-700 hover:border-slate-300'
                                }`}
                            >
                                <div className="flex items-start gap-3">
                                    <div className={`mt-0.5 h-4 w-4 rounded-full border-2 flex items-center justify-center flex-shrink-0 ${
                                        origen === 'nuevo' ? 'border-teal-500 bg-teal-500' : 'border-slate-300'
                                    }`}>
                                        {origen === 'nuevo' && <div className="h-1.5 w-1.5 rounded-full bg-white" />}
                                    </div>
                                    <div>
                                        <p className="font-semibold text-slate-900 dark:text-white text-sm">Nuevo proceso desde cero</p>
                                        <p className="text-xs text-slate-500 mt-0.5">Ingrese manualmente el tipo, modalidad y objeto del contrato.</p>
                                    </div>
                                </div>
                            </button>

                            {/* Opción: desde plantilla */}
                            <button
                                type="button"
                                onClick={() => setOrigen('plantilla')}
                                className={`p-4 rounded-lg border-2 text-left transition-all ${
                                    origen === 'plantilla'
                                        ? 'border-teal-500 bg-teal-50 dark:bg-teal-900/20'
                                        : 'border-slate-200 dark:border-slate-700 hover:border-slate-300'
                                }`}
                            >
                                <div className="flex items-start gap-3">
                                    <div className={`mt-0.5 h-4 w-4 rounded-full border-2 flex items-center justify-center flex-shrink-0 ${
                                        origen === 'plantilla' ? 'border-teal-500 bg-teal-500' : 'border-slate-300'
                                    }`}>
                                        {origen === 'plantilla' && <div className="h-1.5 w-1.5 rounded-full bg-white" />}
                                    </div>
                                    <div className="flex-1">
                                        <div className="flex items-center gap-2">
                                            <p className="font-semibold text-slate-900 dark:text-white text-sm">Usar plantilla guardada</p>
                                            <Layers className="h-3.5 w-3.5 text-teal-500" />
                                        </div>
                                        <p className="text-xs text-slate-500 mt-0.5">Reutilice una plantilla de proceso ya configurada.</p>

                                        {origen === 'plantilla' && (
                                            <div className="mt-3">
                                                <Select value={plantillaId} onValueChange={handleSeleccionarPlantilla}>
                                                    <SelectTrigger className="bg-white dark:bg-slate-900 border-slate-200 dark:border-slate-700 text-sm">
                                                        <SelectValue placeholder="Seleccione una plantilla..." />
                                                    </SelectTrigger>
                                                    <SelectContent>
                                                        {plantillas.filter(p => p.activa).map(p => (
                                                            <SelectItem key={p.id} value={p.id.toString()}>
                                                                {p.nombre} — {p.tipo_contratacion_display}
                                                            </SelectItem>
                                                        ))}
                                                        {plantillas.filter(p => p.activa).length === 0 && (
                                                            <SelectItem value="none" disabled>
                                                                No hay plantillas activas
                                                            </SelectItem>
                                                        )}
                                                    </SelectContent>
                                                </Select>
                                            </div>
                                        )}
                                    </div>
                                </div>
                            </button>

                            {/* Opción: desde proceso anterior */}
                            <button
                                type="button"
                                onClick={() => { setOrigen('proceso_anterior'); setPlantillaId(''); }}
                                className={`p-4 rounded-lg border-2 text-left transition-all ${
                                    origen === 'proceso_anterior'
                                        ? 'border-teal-500 bg-teal-50 dark:bg-teal-900/20'
                                        : 'border-slate-200 dark:border-slate-700 hover:border-slate-300'
                                }`}
                            >
                                <div className="flex items-start gap-3">
                                    <div className={`mt-0.5 h-4 w-4 rounded-full border-2 flex items-center justify-center flex-shrink-0 ${
                                        origen === 'proceso_anterior' ? 'border-teal-500 bg-teal-500' : 'border-slate-300'
                                    }`}>
                                        {origen === 'proceso_anterior' && <div className="h-1.5 w-1.5 rounded-full bg-white" />}
                                    </div>
                                    <div className="flex-1">
                                        <div className="flex items-center gap-2">
                                            <p className="font-semibold text-slate-900 dark:text-white text-sm">Clonar proceso anterior</p>
                                            <Copy className="h-3.5 w-3.5 text-teal-500" />
                                        </div>
                                        <p className="text-xs text-slate-500 mt-0.5">Ideal para contratos recurrentes. Hereda tipo, objeto y estudio previo.</p>

                                        {origen === 'proceso_anterior' && (
                                            <div className="mt-3">
                                                <Select value={procesoBaseId} onValueChange={setProcesoBaseId}>
                                                    <SelectTrigger className="bg-white dark:bg-slate-900 border-slate-200 dark:border-slate-700 text-sm">
                                                        <SelectValue placeholder="Seleccione proceso a clonar..." />
                                                    </SelectTrigger>
                                                    <SelectContent>
                                                        {(procesosRecientes?.results ?? []).map(p => (
                                                            <SelectItem key={p.id} value={p.id.toString()}>
                                                                {p.numero_proceso ?? 'Borrador'} — {p.tipo_contratacion?.replace(/_/g, ' ')} — {p.objeto_contrato.slice(0, 50)}
                                                            </SelectItem>
                                                        ))}
                                                        {!procesosRecientes?.results.length && (
                                                            <SelectItem value="none" disabled>No hay procesos disponibles</SelectItem>
                                                        )}
                                                    </SelectContent>
                                                </Select>
                                            </div>
                                        )}
                                    </div>
                                </div>
                            </button>
                        </div>
                    </div>
                )}

                {/* PASO 1 — Clonación (solo cuando origen = proceso_anterior) */}
                {step === 1 && origen === 'proceso_anterior' && procesoBase && (
                    <div className="space-y-4">
                        <div className="bg-slate-50 dark:bg-slate-800/50 rounded-lg border border-slate-200 dark:border-slate-700 p-4 text-sm">
                            <p className="text-xs font-semibold text-slate-500 uppercase mb-1">Proceso base seleccionado</p>
                            <p className="font-medium text-slate-900 dark:text-white">{procesoBase.numero_proceso ?? 'Borrador'}</p>
                            <p className="text-xs text-slate-500 mt-0.5 line-clamp-2">{procesoBase.objeto_contrato}</p>
                            <div className="flex gap-2 mt-1.5 text-xs text-slate-400">
                                <span>{procesoBase.tipo_contratacion?.replace(/_/g, ' ')}</span>
                                <span>·</span>
                                <span>{procesoBase.modalidad_seleccion?.replace(/_/g, ' ')}</span>
                            </div>
                        </div>

                        <div className="space-y-1.5">
                            <Label>Modificar Objeto (opcional)</Label>
                            <Textarea
                                placeholder={procesoBase.objeto_contrato}
                                className="h-20 resize-none text-sm dark:bg-slate-900 border-slate-200 dark:border-slate-800"
                                value={objetoOverride}
                                onChange={e => setObjetoOverride(e.target.value)}
                            />
                            <p className="text-xs text-slate-400">Deje en blanco para mantener el objeto original.</p>
                        </div>
                    </div>
                )}

                {/* PASO 1 — Configuración del proceso */}
                {step === 1 && origen !== 'proceso_anterior' && (
                    <div className="space-y-5">
                        {/* Banner: proceso basado en SECOP II */}
                        {datosSecopInicial && (
                            <div className="bg-blue-50 dark:bg-blue-900/20 border border-blue-200 dark:border-blue-700 p-3 rounded-lg text-sm">
                                <div className="flex items-start gap-2">
                                    <CheckCircle2 className="h-4 w-4 text-blue-600 dark:text-blue-400 shrink-0 mt-0.5" />
                                    <div className="flex-1 min-w-0">
                                        <span className="font-semibold text-blue-800 dark:text-blue-300">
                                            Basado en proceso del SECOP II
                                        </span>
                                        <p className="text-blue-700 dark:text-blue-400 mt-0.5">
                                            Entidad: <strong>{datosSecopInicial.entidad}</strong> · {datosSecopInicial.departamento}
                                        </p>
                                        {datosSecopInicial.urlSecop && (
                                            <a
                                                href={datosSecopInicial.urlSecop}
                                                target="_blank"
                                                rel="noopener noreferrer"
                                                className="inline-flex items-center gap-1 text-blue-600 dark:text-blue-400 hover:underline text-xs mt-1"
                                            >
                                                <ExternalLink className="w-3 h-3" />
                                                Ver proceso original en SECOP
                                            </a>
                                        )}
                                        <p className="text-xs text-blue-500 dark:text-blue-500 mt-1">
                                            Los campos están pre-llenados. Puede modificarlos antes de continuar.
                                        </p>
                                    </div>
                                </div>
                            </div>
                        )}

                        {plantillaSeleccionada && (
                            <div className="bg-teal-50 dark:bg-teal-900/20 border border-teal-200 dark:border-teal-700 p-3 rounded-lg text-sm text-teal-800 dark:text-teal-300">
                                Usando plantilla: <strong>{plantillaSeleccionada.nombre}</strong>. Puede modificar los campos antes de continuar.
                            </div>
                        )}

                        <div className="grid grid-cols-2 gap-4">
                            <div className="space-y-1.5">
                                <Label>Tipo de Contratación <span className="text-red-500">*</span></Label>
                                <Select
                                    value={formData.tipoContratacion}
                                    onValueChange={v => setFormData(f => ({ ...f, tipoContratacion: v }))}
                                >
                                    <SelectTrigger className="dark:bg-slate-900 border-slate-200 dark:border-slate-800">
                                        <SelectValue placeholder="Seleccione el tipo..." />
                                    </SelectTrigger>
                                    <SelectContent>
                                        {TIPOS_CONTRATACION.map(t => (
                                            <SelectItem key={t.value} value={t.value}>{t.label}</SelectItem>
                                        ))}
                                    </SelectContent>
                                </Select>
                            </div>
                            <div className="space-y-1.5">
                                <Label>Modalidad de Selección <span className="text-red-500">*</span></Label>
                                <Select
                                    value={formData.modalidadSeleccion}
                                    onValueChange={v => setFormData(f => ({ ...f, modalidadSeleccion: v }))}
                                >
                                    <SelectTrigger className="dark:bg-slate-900 border-slate-200 dark:border-slate-800">
                                        <SelectValue placeholder="Seleccione modalidad..." />
                                    </SelectTrigger>
                                    <SelectContent>
                                        {MODALIDADES.map(m => (
                                            <SelectItem key={m.value} value={m.value}>{m.label}</SelectItem>
                                        ))}
                                    </SelectContent>
                                </Select>
                            </div>
                        </div>

                        <div className="space-y-1.5">
                            <Label>Rol del Contratista</Label>
                            <div className="flex gap-2">
                                <Input
                                    placeholder="Ej: Contador Público, Ingeniero Civil..."
                                    className="dark:bg-slate-900 border-slate-200 dark:border-slate-800 text-sm"
                                    value={formData.rolContratista}
                                    onChange={e => setFormData(f => ({ ...f, rolContratista: e.target.value }))}
                                />
                                <Button
                                    type="button"
                                    variant="outline"
                                    size="sm"
                                    className="shrink-0 gap-1.5 border-violet-200 text-violet-700 hover:bg-violet-50 dark:border-violet-700 dark:text-violet-400 dark:hover:bg-violet-900/20"
                                    disabled={!formData.tipoContratacion || !formData.rolContratista || iaSugeriendo}
                                    onClick={handleSugerirIA}
                                >
                                    {iaSugeriendo
                                        ? <Loader2 className="h-3.5 w-3.5 animate-spin" />
                                        : <Sparkles className="h-3.5 w-3.5" />
                                    }
                                    {iaSugeriendo ? 'Generando...' : 'Sugerir con IA'}
                                </Button>
                            </div>
                        </div>

                        <div className="space-y-1.5">
                            <Label>Objeto del Contrato <span className="text-red-500">*</span></Label>
                            <Textarea
                                placeholder="Ingrese la descripción detallada del objeto a contratar..."
                                className="h-28 dark:bg-slate-900 border-slate-200 dark:border-slate-800 resize-none text-sm"
                                value={formData.descripcion}
                                onChange={e => setFormData(f => ({ ...f, descripcion: e.target.value }))}
                            />
                            <p className="text-xs text-slate-400">{formData.descripcion.length} caracteres</p>
                        </div>

                        {iaObligaciones.length > 0 && (
                            <div className="bg-violet-50 dark:bg-violet-900/20 border border-violet-200 dark:border-violet-700 rounded-lg p-3 space-y-1.5">
                                <p className="text-xs font-semibold text-violet-700 dark:text-violet-400 flex items-center gap-1.5">
                                    <Sparkles className="h-3.5 w-3.5" />
                                    Obligaciones sugeridas por IA (se guardan al crear el proceso)
                                </p>
                                <ul className="space-y-1">
                                    {iaObligaciones.map((o, i) => (
                                        <li key={i} className="text-xs text-violet-900 dark:text-violet-300 flex gap-2">
                                            <span className="shrink-0 text-violet-400">{i + 1}.</span>
                                            {o}
                                        </li>
                                    ))}
                                </ul>
                            </div>
                        )}

                        {iaError && (
                            <p className="text-xs text-red-500 flex items-center gap-1">
                                <AlertCircle className="h-3.5 w-3.5" />
                                {iaError}
                            </p>
                        )}
                    </div>
                )}

                {/* PASO 2 — Checklist documental */}
                {step === 2 && (
                    <div className="space-y-4">
                        <p className="text-sm text-slate-600 dark:text-slate-300">
                            Documentos requeridos para la etapa precontractual según la modalidad
                            <strong> {MODALIDADES.find(m => m.value === formData.modalidadSeleccion)?.label ?? formData.modalidadSeleccion}</strong>.
                            Marque los que tenga listos.
                        </p>

                        {documentosChecklist.length === 0 ? (
                            <div className="py-8 text-center text-slate-400 text-sm">
                                No hay documentos configurados para esta modalidad.
                            </div>
                        ) : (
                            <div className="space-y-2 max-h-[320px] overflow-y-auto pr-1">
                                {documentosChecklist
                                    .sort((a, b) => a.orden - b.orden)
                                    .map(doc => {
                                        const checked = docsAceptados.has(doc.tipo);
                                        return (
                                            <button
                                                key={doc.tipo}
                                                type="button"
                                                onClick={() => toggleDocAceptado(doc.tipo)}
                                                className={`w-full flex items-start gap-3 p-3 rounded-lg border text-left transition-colors ${
                                                    checked
                                                        ? 'border-teal-200 bg-teal-50 dark:bg-teal-900/20 dark:border-teal-700'
                                                        : 'border-slate-200 dark:border-slate-700 hover:bg-slate-50 dark:hover:bg-slate-800/50'
                                                }`}
                                            >
                                                {checked
                                                    ? <CheckCircle2 className="h-5 w-5 text-teal-600 flex-shrink-0 mt-0.5" />
                                                    : <Circle className="h-5 w-5 text-slate-300 flex-shrink-0 mt-0.5" />
                                                }
                                                <div className="flex-1 min-w-0">
                                                    <div className="flex items-center gap-2">
                                                        <span className="text-sm font-medium text-slate-900 dark:text-white">
                                                            {doc.nombre}
                                                        </span>
                                                        {doc.obligatorio && (
                                                            <Badge variant="outline" className="text-[10px] border-red-200 text-red-600 bg-red-50 px-1">
                                                                Obligatorio
                                                            </Badge>
                                                        )}
                                                    </div>
                                                    {doc.normativa.length > 0 && (
                                                        <p className="text-xs text-slate-400 mt-0.5 truncate">
                                                            {doc.normativa[0].norma}, Art. {doc.normativa[0].articulo}
                                                        </p>
                                                    )}
                                                </div>
                                            </button>
                                        );
                                    })}
                            </div>
                        )}

                        <p className="text-xs text-slate-400">
                            {docsAceptados.size}/{documentosChecklist.length} documentos marcados.
                            El proceso se crea de todas formas; esto es un checklist de referencia.
                        </p>
                    </div>
                )}

                {/* PASO 3 — Confirmación */}
                {step === 3 && (
                    <div className="space-y-4">
                        <p className="text-sm text-slate-600 dark:text-slate-300 font-medium">
                            Revise el resumen antes de crear el proceso:
                        </p>

                        <div className="bg-slate-50 dark:bg-slate-800/50 rounded-lg border border-slate-200 dark:border-slate-700 divide-y divide-slate-200 dark:divide-slate-700">
                            <div className="px-4 py-3 grid grid-cols-[140px_1fr] gap-2">
                                <span className="text-xs font-semibold text-slate-500 uppercase">CDP</span>
                                <span className="text-sm font-medium text-slate-900 dark:text-white">#{cdpId}</span>
                            </div>
                            {origen === 'proceso_anterior' && procesoBase ? (
                                <>
                                    <div className="px-4 py-3 grid grid-cols-[140px_1fr] gap-2">
                                        <span className="text-xs font-semibold text-slate-500 uppercase">Proceso base</span>
                                        <span className="text-sm text-teal-700 dark:text-teal-400">
                                            {procesoBase.numero_proceso ?? 'Borrador'} — {procesoBase.tipo_contratacion?.replace(/_/g, ' ')}
                                        </span>
                                    </div>
                                    <div className="px-4 py-3 grid grid-cols-[140px_1fr] gap-2">
                                        <span className="text-xs font-semibold text-slate-500 uppercase">Objeto</span>
                                        <span className="text-sm text-slate-700 dark:text-slate-300 line-clamp-3">
                                            {objetoOverride.trim() || procesoBase.objeto_contrato}
                                        </span>
                                    </div>
                                </>
                            ) : (
                                <>
                                    <div className="px-4 py-3 grid grid-cols-[140px_1fr] gap-2">
                                        <span className="text-xs font-semibold text-slate-500 uppercase">Tipo</span>
                                        <span className="text-sm text-slate-700 dark:text-slate-300">
                                            {TIPOS_CONTRATACION.find(t => t.value === formData.tipoContratacion)?.label ?? formData.tipoContratacion}
                                        </span>
                                    </div>
                                    <div className="px-4 py-3 grid grid-cols-[140px_1fr] gap-2">
                                        <span className="text-xs font-semibold text-slate-500 uppercase">Modalidad</span>
                                        <span className="text-sm text-slate-700 dark:text-slate-300">
                                            {MODALIDADES.find(m => m.value === formData.modalidadSeleccion)?.label ?? formData.modalidadSeleccion}
                                        </span>
                                    </div>
                                    <div className="px-4 py-3 grid grid-cols-[140px_1fr] gap-2">
                                        <span className="text-xs font-semibold text-slate-500 uppercase">Objeto</span>
                                        <span className="text-sm text-slate-700 dark:text-slate-300 line-clamp-3">{formData.descripcion}</span>
                                    </div>
                                </>
                            )}
                            {plantillaSeleccionada && (
                                <div className="px-4 py-3 grid grid-cols-[140px_1fr] gap-2">
                                    <span className="text-xs font-semibold text-slate-500 uppercase">Plantilla</span>
                                    <span className="text-sm text-teal-700 dark:text-teal-400">{plantillaSeleccionada.nombre}</span>
                                </div>
                            )}
                            <div className="px-4 py-3 grid grid-cols-[140px_1fr] gap-2">
                                <span className="text-xs font-semibold text-slate-500 uppercase">Documentos</span>
                                <span className="text-sm text-slate-700 dark:text-slate-300">
                                    {docsAceptados.size}/{documentosChecklist.length} listos
                                </span>
                            </div>
                        </div>

                        <p className="text-xs text-slate-500">
                            Al confirmar se generarán los estudios previos y documentos iniciales del proceso.
                        </p>

                        {error && (
                            <div className="flex items-start gap-2 p-3 rounded-lg bg-red-50 dark:bg-red-900/20 border border-red-200 dark:border-red-700 text-sm text-red-700 dark:text-red-300">
                                <AlertCircle className="h-4 w-4 flex-shrink-0 mt-0.5" />
                                {error}
                            </div>
                        )}
                    </div>
                )}

                {/* Footer */}
                <div className="flex items-center justify-between pt-5 mt-2 border-t border-slate-200 dark:border-slate-800">
                    <Button
                        variant="outline"
                        onClick={step === 0 ? () => handleClose(false) : handleBack}
                        disabled={submitting}
                    >
                        {step === 0 ? 'Cancelar' : 'Anterior'}
                    </Button>

                    <Button
                        className="bg-teal-600 hover:bg-teal-700 text-white min-w-[160px]"
                        onClick={step === 3 ? handleSubmit : handleNext}
                        disabled={
                            submitting ||
                            (step === 0 && origen === 'plantilla' && !plantillaId) ||
                            (step === 1 && !isStep1Valid)
                        }
                    >
                        {submitting ? (
                            <><Loader2 className="h-4 w-4 mr-2 animate-spin" />Creando proceso...</>
                        ) : step === 3 ? (
                            'Crear Proceso'
                        ) : step === 1 ? (
                            <>Revisar Documentos <ChevronRight className="h-4 w-4 ml-1" /></>
                        ) : (
                            <>Continuar <ChevronRight className="h-4 w-4 ml-1" /></>
                        )}
                    </Button>
                </div>
            </DialogContent>
        </Dialog>
    );
}
