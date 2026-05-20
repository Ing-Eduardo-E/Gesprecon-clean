/**
 * ConfiguracionContratacionPage
 *
 * Página de configuración del módulo de contratación pública.
 * - Tab 1: Plantillas de Proceso (CRUD multi-tenant)
 * - Tab 2: Tipos de Documento (referencia — catálogo SIA)
 */

import React, { useState } from 'react';
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { useNavigate } from 'react-router-dom';

import { Button } from '@/components/ui/button';
import { Badge } from '@/components/ui/badge';
import { Label } from '@/components/ui/label';
import { Input } from '@/components/ui/input';
import { Textarea } from '@/components/ui/textarea';
import {
    Select,
    SelectContent,
    SelectItem,
    SelectTrigger,
    SelectValue,
} from '@/components/ui/select';
import {
    Dialog,
    DialogContent,
    DialogHeader,
    DialogTitle,
    DialogFooter,
} from '@/components/ui/dialog';
import {
    AlertDialog,
    AlertDialogAction,
    AlertDialogCancel,
    AlertDialogContent,
    AlertDialogDescription,
    AlertDialogFooter,
    AlertDialogHeader,
    AlertDialogTitle,
} from '@/components/ui/alert-dialog';
import {
    Settings,
    FileText,
    Layers,
    Plus,
    Pencil,
    Trash2,
    ToggleLeft,
    ToggleRight,
    ArrowLeft,
    Loader2,
    AlertCircle,
    Book,
} from 'lucide-react';

import { procesoService } from '../services/procesoService';
import { DOCUMENTOS_POR_MODALIDAD } from '../config/documentosModalidad';
import type { PlantillaProcesoResumen, PlantillaProcesoData } from '../types/procesoApi.types';

// ── Catálogos ─────────────────────────────────────────────────────────────────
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

// ── Tabs ──────────────────────────────────────────────────────────────────────
type Tab = 'plantillas' | 'documentos';

// ── Formulario vacío ──────────────────────────────────────────────────────────
const EMPTY_FORM: PlantillaProcesoData = {
    nombre: '',
    tipo_contratacion: '',
    modalidad_seleccion: '',
    objeto_template: '',
    plazo_dias: 30,
    forma_pago: '',
    activa: true,
};

// ═══════════════════════════════════════════════════════════════════════════════
// Página principal
// ═══════════════════════════════════════════════════════════════════════════════

export function ConfiguracionContratacionPage() {
    const navigate = useNavigate();
    const qc = useQueryClient();
    const [activeTab, setActiveTab] = useState<Tab>('plantillas');

    // ── Modal estado ──────────────────────────────────────────────────────────
    const [modalOpen, setModalOpen] = useState(false);
    const [editingId, setEditingId] = useState<number | null>(null);
    const [form, setForm] = useState<PlantillaProcesoData>(EMPTY_FORM);
    const [formError, setFormError] = useState<string | null>(null);

    // ── Confirm delete ────────────────────────────────────────────────────────
    const [deleteId, setDeleteId] = useState<number | null>(null);

    // ── Query: plantillas ─────────────────────────────────────────────────────
    const { data: plantillas = [], isLoading } = useQuery<PlantillaProcesoResumen[]>({
        queryKey: ['contratacion', 'plantillas'],
        queryFn: procesoService.getPlantillas,
        staleTime: 2 * 60 * 1000,
    });

    // ── Mutations ─────────────────────────────────────────────────────────────
    const invalidate = () => qc.invalidateQueries({ queryKey: ['contratacion', 'plantillas'] });

    const crearMut = useMutation({
        mutationFn: (data: PlantillaProcesoData) => procesoService.crearPlantilla(data),
        onSuccess: () => { invalidate(); closeModal(); },
        onError: (e: Error) => setFormError(e?.response?.data?.detail ?? 'Error al crear plantilla.'),
    });

    const editarMut = useMutation({
        mutationFn: ({ id, data }: { id: number; data: Partial<PlantillaProcesoData> }) =>
            procesoService.actualizarPlantilla(id, data),
        onSuccess: () => { invalidate(); closeModal(); },
        onError: (e: Error) => setFormError(e?.response?.data?.detail ?? 'Error al actualizar.'),
    });

    const eliminarMut = useMutation({
        mutationFn: (id: number) => procesoService.eliminarPlantilla(id),
        onSuccess: () => { invalidate(); setDeleteId(null); },
    });

    const toggleMut = useMutation({
        mutationFn: (id: number) => procesoService.toggleActivaPlantilla(id),
        onSuccess: () => invalidate(),
    });

    // ── Handlers ──────────────────────────────────────────────────────────────
    const openCreate = () => {
        setEditingId(null);
        setForm(EMPTY_FORM);
        setFormError(null);
        setModalOpen(true);
    };

    const openEdit = (p: PlantillaProcesoResumen) => {
        setEditingId(p.id);
        setForm({
            nombre: p.nombre,
            tipo_contratacion: p.tipo_contratacion,
            modalidad_seleccion: p.modalidad_seleccion,
            objeto_template: p.objeto_template,
            plazo_dias: p.plazo_dias,
            forma_pago: p.forma_pago,
            activa: p.activa,
            obligaciones_contratista: p.obligaciones_contratista,
            obligaciones_contratante: p.obligaciones_contratante,
        });
        setFormError(null);
        setModalOpen(true);
    };

    const closeModal = () => {
        setModalOpen(false);
        setEditingId(null);
        setForm(EMPTY_FORM);
        setFormError(null);
    };

    const handleSave = () => {
        if (!form.nombre.trim() || !form.tipo_contratacion || !form.modalidad_seleccion || !form.objeto_template.trim()) {
            setFormError('Complete los campos obligatorios: nombre, tipo, modalidad y objeto.');
            return;
        }
        if (editingId) {
            editarMut.mutate({ id: editingId, data: form });
        } else {
            crearMut.mutate(form);
        }
    };

    const isSaving = crearMut.isPending || editarMut.isPending;

    // ── Documentos únicos (agrupados por tipo) ────────────────────────────────
    const todosDocumentos = Array.from(
        new Map(
            DOCUMENTOS_POR_MODALIDAD
                .flatMap(c => c.documentos)
                .map(d => [d.tipo, d])
        ).values()
    ).sort((a, b) => a.nombre.localeCompare(b.nombre));

    // ── Render ────────────────────────────────────────────────────────────────
    return (
        <div className="container mx-auto py-6 space-y-6 max-w-5xl">
            {/* Header */}
            <div className="flex items-center justify-between">
                <div className="flex items-center gap-3">
                    <button
                        onClick={() => navigate('/dashboard/contratacion')}
                        className="p-2 rounded-lg hover:bg-slate-100 dark:hover:bg-slate-800 text-slate-500 transition-colors"
                    >
                        <ArrowLeft className="h-5 w-5" />
                    </button>
                    <div>
                        <h1 className="text-2xl font-bold text-slate-900 dark:text-white flex items-center gap-2">
                            <Settings className="h-6 w-6 text-teal-600" />
                            Configuración Contratación
                        </h1>
                        <p className="text-sm text-slate-500 dark:text-slate-400 mt-0.5">
                            Plantillas de proceso y catálogo de documentos
                        </p>
                    </div>
                </div>
            </div>

            {/* Tabs */}
            <div className="flex border-b border-slate-200 dark:border-slate-800">
                <button
                    onClick={() => setActiveTab('plantillas')}
                    className={`flex items-center gap-2 px-4 py-2.5 text-sm font-medium border-b-2 transition-colors ${
                        activeTab === 'plantillas'
                            ? 'border-teal-500 text-teal-600'
                            : 'border-transparent text-slate-500 hover:text-slate-700 dark:hover:text-slate-300'
                    }`}
                >
                    <Layers className="h-4 w-4" />
                    Plantillas de Proceso
                </button>
                <button
                    onClick={() => setActiveTab('documentos')}
                    className={`flex items-center gap-2 px-4 py-2.5 text-sm font-medium border-b-2 transition-colors ${
                        activeTab === 'documentos'
                            ? 'border-teal-500 text-teal-600'
                            : 'border-transparent text-slate-500 hover:text-slate-700 dark:hover:text-slate-300'
                    }`}
                >
                    <Book className="h-4 w-4" />
                    Tipos de Documento
                    <Badge variant="outline" className="text-[10px] px-1.5">{todosDocumentos.length}</Badge>
                </button>
            </div>

            {/* ── TAB: Plantillas ── */}
            {activeTab === 'plantillas' && (
                <div className="space-y-4">
                    <div className="flex justify-between items-center">
                        <p className="text-sm text-slate-500 dark:text-slate-400">
                            Las plantillas permiten reutilizar configuraciones de procesos contractuales frecuentes.
                        </p>
                        <Button
                            onClick={openCreate}
                            size="sm"
                            className="bg-teal-600 hover:bg-teal-700 text-white"
                        >
                            <Plus className="h-4 w-4 mr-1.5" />
                            Nueva Plantilla
                        </Button>
                    </div>

                    {isLoading ? (
                        <div className="flex justify-center py-12">
                            <Loader2 className="h-8 w-8 animate-spin text-teal-500" />
                        </div>
                    ) : plantillas.length === 0 ? (
                        <div className="flex flex-col items-center justify-center py-16 text-slate-400">
                            <Layers className="h-12 w-12 mb-3 opacity-40" />
                            <p className="font-medium">No hay plantillas configuradas</p>
                            <p className="text-sm mt-1">Cree la primera plantilla para agilizar sus procesos.</p>
                            <Button onClick={openCreate} variant="outline" size="sm" className="mt-4">
                                <Plus className="h-4 w-4 mr-1.5" />
                                Crear Plantilla
                            </Button>
                        </div>
                    ) : (
                        <div className="grid gap-3">
                            {plantillas.map(p => (
                                <div
                                    key={p.id}
                                    className="border border-slate-200 dark:border-slate-700 rounded-lg p-4 bg-white dark:bg-slate-900 hover:shadow-sm transition-shadow"
                                >
                                    <div className="flex items-start justify-between gap-4">
                                        <div className="flex-1 min-w-0">
                                            <div className="flex items-center gap-2 flex-wrap">
                                                <span className="font-semibold text-slate-900 dark:text-white text-sm">{p.nombre}</span>
                                                <Badge
                                                    variant="outline"
                                                    className={p.activa
                                                        ? 'text-teal-700 border-teal-200 bg-teal-50 text-[10px] px-1.5'
                                                        : 'text-slate-500 border-slate-200 bg-slate-50 text-[10px] px-1.5'}
                                                >
                                                    {p.activa ? 'Activa' : 'Inactiva'}
                                                </Badge>
                                            </div>
                                            <p className="text-xs text-slate-500 mt-1 line-clamp-2">{p.objeto_template}</p>
                                            <div className="flex items-center gap-3 mt-2 text-xs text-slate-400">
                                                <span>{p.tipo_contratacion_display}</span>
                                                <span>·</span>
                                                <span>{MODALIDADES.find(m => m.value === p.modalidad_seleccion)?.label ?? p.modalidad_seleccion}</span>
                                                {p.plazo_dias > 0 && (
                                                    <>
                                                        <span>·</span>
                                                        <span>{p.plazo_dias} días ({p.plazo_meses_aproximado} meses)</span>
                                                    </>
                                                )}
                                            </div>
                                        </div>

                                        <div className="flex items-center gap-1 flex-shrink-0">
                                            <button
                                                title={p.activa ? 'Desactivar' : 'Activar'}
                                                onClick={() => toggleMut.mutate(p.id)}
                                                className="p-1.5 rounded hover:bg-slate-100 dark:hover:bg-slate-800 text-slate-400 hover:text-teal-600 transition-colors"
                                            >
                                                {p.activa
                                                    ? <ToggleRight className="h-4 w-4 text-teal-600" />
                                                    : <ToggleLeft className="h-4 w-4" />}
                                            </button>
                                            <button
                                                title="Editar"
                                                onClick={() => openEdit(p)}
                                                className="p-1.5 rounded hover:bg-slate-100 dark:hover:bg-slate-800 text-slate-400 hover:text-blue-600 transition-colors"
                                            >
                                                <Pencil className="h-4 w-4" />
                                            </button>
                                            <button
                                                title="Eliminar"
                                                onClick={() => setDeleteId(p.id)}
                                                className="p-1.5 rounded hover:bg-slate-100 dark:hover:bg-slate-800 text-slate-400 hover:text-red-600 transition-colors"
                                            >
                                                <Trash2 className="h-4 w-4" />
                                            </button>
                                        </div>
                                    </div>
                                </div>
                            ))}
                        </div>
                    )}
                </div>
            )}

            {/* ── TAB: Tipos de Documento ── */}
            {activeTab === 'documentos' && (
                <div className="space-y-4">
                    <p className="text-sm text-slate-500 dark:text-slate-400">
                        Catálogo de referencia de documentos contractuales según normativa colombiana (Decreto 1082/2015, Ley 80/1993 y concordantes).
                        Este catálogo es de consulta; se configura automáticamente según la modalidad de selección.
                    </p>

                    <div className="grid gap-2">
                        {todosDocumentos.map(doc => (
                            <div
                                key={doc.tipo}
                                className="flex items-start gap-3 p-3 rounded-lg border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-900"
                            >
                                <FileText className="h-4 w-4 text-teal-500 flex-shrink-0 mt-0.5" />
                                <div className="flex-1 min-w-0">
                                    <div className="flex items-center gap-2">
                                        <span className="text-sm font-medium text-slate-900 dark:text-white">{doc.nombre}</span>
                                        {doc.obligatorio && (
                                            <Badge variant="outline" className="text-[10px] border-red-200 text-red-600 bg-red-50 px-1">
                                                Obligatorio
                                            </Badge>
                                        )}
                                    </div>
                                    <p className="text-xs text-slate-400 font-mono mt-0.5">{doc.tipo}</p>
                                    {doc.normativa.length > 0 && (
                                        <p className="text-xs text-slate-400 mt-1">
                                            {doc.normativa.map(n => `${n.norma} Art. ${n.articulo}`).join(' · ')}
                                        </p>
                                    )}
                                </div>
                            </div>
                        ))}
                    </div>
                </div>
            )}

            {/* ── Modal Crear / Editar Plantilla ── */}
            <Dialog open={modalOpen} onOpenChange={open => { if (!open) closeModal(); }}>
                <DialogContent className="sm:max-w-[600px] bg-white dark:bg-slate-900 max-h-[90vh] overflow-y-auto">
                    <DialogHeader>
                        <DialogTitle className="flex items-center gap-2">
                            <Layers className="h-5 w-5 text-teal-600" />
                            {editingId ? 'Editar Plantilla' : 'Nueva Plantilla de Proceso'}
                        </DialogTitle>
                    </DialogHeader>

                    <div className="space-y-4 py-2">
                        {/* Nombre */}
                        <div className="space-y-1.5">
                            <Label>Nombre de la Plantilla <span className="text-red-500">*</span></Label>
                            <Input
                                placeholder="Ej: Prestación Servicios Profesionales – Contratación Directa"
                                value={form.nombre}
                                onChange={e => setForm(f => ({ ...f, nombre: e.target.value }))}
                            />
                        </div>

                        {/* Tipo + Modalidad */}
                        <div className="grid grid-cols-2 gap-3">
                            <div className="space-y-1.5">
                                <Label>Tipo de Contratación <span className="text-red-500">*</span></Label>
                                <Select
                                    value={form.tipo_contratacion}
                                    onValueChange={v => setForm(f => ({ ...f, tipo_contratacion: v }))}
                                >
                                    <SelectTrigger><SelectValue placeholder="Seleccione..." /></SelectTrigger>
                                    <SelectContent>
                                        {TIPOS_CONTRATACION.map(t => (
                                            <SelectItem key={t.value} value={t.value}>{t.label}</SelectItem>
                                        ))}
                                    </SelectContent>
                                </Select>
                            </div>
                            <div className="space-y-1.5">
                                <Label>Modalidad <span className="text-red-500">*</span></Label>
                                <Select
                                    value={form.modalidad_seleccion}
                                    onValueChange={v => setForm(f => ({ ...f, modalidad_seleccion: v }))}
                                >
                                    <SelectTrigger><SelectValue placeholder="Seleccione..." /></SelectTrigger>
                                    <SelectContent>
                                        {MODALIDADES.map(m => (
                                            <SelectItem key={m.value} value={m.value}>{m.label}</SelectItem>
                                        ))}
                                    </SelectContent>
                                </Select>
                            </div>
                        </div>

                        {/* Objeto template */}
                        <div className="space-y-1.5">
                            <Label>Objeto del Contrato (Plantilla) <span className="text-red-500">*</span></Label>
                            <Textarea
                                placeholder="Texto base del objeto que se usará como punto de partida..."
                                className="h-24 resize-none text-sm"
                                value={form.objeto_template}
                                onChange={e => setForm(f => ({ ...f, objeto_template: e.target.value }))}
                            />
                        </div>

                        {/* Plazo + Forma de pago */}
                        <div className="grid grid-cols-2 gap-3">
                            <div className="space-y-1.5">
                                <Label>Plazo (días)</Label>
                                <Input
                                    type="number"
                                    min={1}
                                    value={form.plazo_dias ?? ''}
                                    onChange={e => setForm(f => ({ ...f, plazo_dias: parseInt(e.target.value) || 0 }))}
                                />
                            </div>
                            <div className="space-y-1.5">
                                <Label>Forma de Pago</Label>
                                <Input
                                    placeholder="Ej: Mensual vencida"
                                    value={form.forma_pago ?? ''}
                                    onChange={e => setForm(f => ({ ...f, forma_pago: e.target.value }))}
                                />
                            </div>
                        </div>

                        {/* Error */}
                        {formError && (
                            <div className="flex items-start gap-2 p-3 rounded-lg bg-red-50 dark:bg-red-900/20 border border-red-200 text-sm text-red-700 dark:text-red-300">
                                <AlertCircle className="h-4 w-4 flex-shrink-0 mt-0.5" />
                                {formError}
                            </div>
                        )}
                    </div>

                    <DialogFooter>
                        <Button variant="outline" onClick={closeModal} disabled={isSaving}>
                            Cancelar
                        </Button>
                        <Button
                            onClick={handleSave}
                            disabled={isSaving}
                            className="bg-teal-600 hover:bg-teal-700 text-white"
                        >
                            {isSaving
                                ? <><Loader2 className="h-4 w-4 mr-2 animate-spin" />Guardando...</>
                                : editingId ? 'Actualizar Plantilla' : 'Crear Plantilla'
                            }
                        </Button>
                    </DialogFooter>
                </DialogContent>
            </Dialog>

            {/* ── Confirm Delete ── */}
            <AlertDialog open={deleteId !== null} onOpenChange={open => { if (!open) setDeleteId(null); }}>
                <AlertDialogContent>
                    <AlertDialogHeader>
                        <AlertDialogTitle>¿Eliminar esta plantilla?</AlertDialogTitle>
                        <AlertDialogDescription>
                            Esta acción no se puede deshacer. La plantilla será eliminada permanentemente.
                        </AlertDialogDescription>
                    </AlertDialogHeader>
                    <AlertDialogFooter>
                        <AlertDialogCancel>Cancelar</AlertDialogCancel>
                        <AlertDialogAction
                            onClick={() => deleteId && eliminarMut.mutate(deleteId)}
                            className="bg-red-600 hover:bg-red-700"
                        >
                            Eliminar
                        </AlertDialogAction>
                    </AlertDialogFooter>
                </AlertDialogContent>
            </AlertDialog>
        </div>
    );
}

export default ConfiguracionContratacionPage;
