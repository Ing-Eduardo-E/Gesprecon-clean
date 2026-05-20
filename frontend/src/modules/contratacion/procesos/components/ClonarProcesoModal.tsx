/**
 * ClonarProcesoModal
 *
 * Modal para clonar un proceso de contratación existente hacia un nuevo CDP.
 * Copia la configuración del proceso base (tipo, modalidad, objeto, estudio previo)
 * y permite sobrescribir el objeto antes de confirmar.
 */

import React, { useState } from 'react';
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import {
    Dialog,
    DialogContent,
    DialogHeader,
    DialogTitle,
    DialogFooter,
} from '@/components/ui/dialog';
import { Button } from '@/components/ui/button';
import { Label } from '@/components/ui/label';
import { Textarea } from '@/components/ui/textarea';
import {
    Select,
    SelectContent,
    SelectItem,
    SelectTrigger,
    SelectValue,
} from '@/components/ui/select';
import { AlertCircle, Copy, Loader2 } from 'lucide-react';
import { procesoService } from '../../services/procesoService';
import type { CDPDisponible, ProcesoResumen } from '../../types/procesoApi.types';

// ─────────────────────────────────────────────────────────────────────────────

interface ClonarProcesoModalProps {
    proceso: ProcesoResumen | null;
    open: boolean;
    onOpenChange: (open: boolean) => void;
    onSuccess?: () => void;
}

export function ClonarProcesoModal({
    proceso,
    open,
    onOpenChange,
    onSuccess,
}: ClonarProcesoModalProps) {
    const qc = useQueryClient();

    const [cdpId, setCdpId] = useState<string>('');
    const [objetoOverride, setObjetoOverride] = useState<string>('');
    const [error, setError] = useState<string | null>(null);

    // CDPs disponibles para destino
    const { data: cdps = [], isLoading: loadingCdps } = useQuery<CDPDisponible[]>({
        queryKey: ['contratacion', 'cdps_disponibles'],
        queryFn: procesoService.getCdpsDisponibles,
        staleTime: 2 * 60 * 1000,
        enabled: open,
    });

    // Mutation: clonar
    const clonarMut = useMutation({
        mutationFn: () => {
            if (!proceso?.id || !cdpId) throw new Error('Datos insuficientes.');
            const overrides = objetoOverride.trim()
                ? { datos_proceso: { objeto_contrato: objetoOverride.trim() } }
                : {};
            return procesoService.clonarProceso(proceso.id, parseInt(cdpId, 10), overrides, true);
        },
        onSuccess: () => {
            qc.invalidateQueries({ queryKey: ['contratacion', 'procesos_recientes'] });
            qc.invalidateQueries({ queryKey: ['contratacion', 'procesos'] });
            qc.invalidateQueries({ queryKey: ['contratacion', 'cdps_disponibles'] });
            onSuccess?.();
            handleClose();
        },
        onError: (e: Error) => {
            const msg =
                e?.response?.data?.error ??
                e?.response?.data?.detail ??
                'Error al clonar el proceso. Intente nuevamente.';
            setError(msg);
        },
    });

    const handleClose = () => {
        setCdpId('');
        setObjetoOverride('');
        setError(null);
        clonarMut.reset();
        onOpenChange(false);
    };

    if (!proceso) return null;

    return (
        <Dialog open={open} onOpenChange={open => { if (!open) handleClose(); }}>
            <DialogContent className="sm:max-w-[500px] bg-white dark:bg-slate-900">
                <DialogHeader>
                    <DialogTitle className="flex items-center gap-2">
                        <Copy className="h-5 w-5 text-teal-600" />
                        Clonar Proceso
                    </DialogTitle>
                </DialogHeader>

                <div className="space-y-4 py-2">
                    {/* Info del proceso base */}
                    <div className="bg-slate-50 dark:bg-slate-800/50 rounded-lg border border-slate-200 dark:border-slate-700 p-3 text-sm">
                        <p className="text-xs font-semibold text-slate-500 uppercase mb-1">Proceso base</p>
                        <p className="font-medium text-slate-900 dark:text-white">
                            {proceso.numero_proceso ?? 'Borrador'}
                        </p>
                        <p className="text-xs text-slate-500 mt-0.5 line-clamp-2">{proceso.objeto_contrato}</p>
                        <div className="flex gap-2 mt-1.5 text-xs text-slate-400">
                            <span>{proceso.tipo_contratacion?.replace(/_/g, ' ')}</span>
                            <span>·</span>
                            <span>{proceso.modalidad_seleccion?.replace(/_/g, ' ')}</span>
                        </div>
                    </div>

                    {/* Selección de CDP destino */}
                    <div className="space-y-1.5">
                        <Label>CDP Destino <span className="text-red-500">*</span></Label>
                        <Select value={cdpId} onValueChange={setCdpId}>
                            <SelectTrigger className="dark:bg-slate-900 border-slate-200 dark:border-slate-800">
                                <SelectValue placeholder={loadingCdps ? 'Cargando CDPs...' : 'Seleccione un CDP disponible...'} />
                            </SelectTrigger>
                            <SelectContent>
                                {!loadingCdps && cdps.length === 0 && (
                                    <SelectItem value="none" disabled>
                                        No hay CDPs disponibles
                                    </SelectItem>
                                )}
                                {cdps.map(c => (
                                    <SelectItem key={c.id} value={c.id.toString()}>
                                        {c.numero_cdp} — ${parseFloat(c.disponible).toLocaleString('es-CO')}
                                    </SelectItem>
                                ))}
                            </SelectContent>
                        </Select>
                        <p className="text-xs text-slate-400">
                            El nuevo proceso utilizará los fondos de este CDP.
                        </p>
                    </div>

                    {/* Objeto override (opcional) */}
                    <div className="space-y-1.5">
                        <Label>Modificar Objeto (opcional)</Label>
                        <Textarea
                            placeholder={proceso.objeto_contrato}
                            className="h-20 resize-none text-sm dark:bg-slate-900 border-slate-200 dark:border-slate-800"
                            value={objetoOverride}
                            onChange={e => setObjetoOverride(e.target.value)}
                        />
                        <p className="text-xs text-slate-400">
                            Deje en blanco para mantener el objeto del proceso original.
                        </p>
                    </div>

                    {/* Error */}
                    {error && (
                        <div className="flex items-start gap-2 p-3 rounded-lg bg-red-50 dark:bg-red-900/20 border border-red-200 text-sm text-red-700 dark:text-red-300">
                            <AlertCircle className="h-4 w-4 flex-shrink-0 mt-0.5" />
                            {error}
                        </div>
                    )}
                </div>

                <DialogFooter>
                    <Button variant="outline" onClick={handleClose} disabled={clonarMut.isPending}>
                        Cancelar
                    </Button>
                    <Button
                        onClick={() => clonarMut.mutate()}
                        disabled={!cdpId || clonarMut.isPending}
                        className="bg-teal-600 hover:bg-teal-700 text-white"
                    >
                        {clonarMut.isPending
                            ? <><Loader2 className="h-4 w-4 mr-2 animate-spin" />Clonando...</>
                            : <><Copy className="h-4 w-4 mr-2" />Clonar Proceso</>
                        }
                    </Button>
                </DialogFooter>
            </DialogContent>
        </Dialog>
    );
}
