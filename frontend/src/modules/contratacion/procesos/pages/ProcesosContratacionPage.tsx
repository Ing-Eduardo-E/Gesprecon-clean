/**
 * Página principal del módulo de Procesos de Contratación
 * Lista de procesos con asistente precontractual (IA + 3 orígenes)
 */

import { useState } from 'react';
import { useQuery, useQueryClient } from '@tanstack/react-query';
import { Button } from '@/components/ui/button';
import {
    Select,
    SelectContent,
    SelectItem,
    SelectTrigger,
    SelectValue,
} from '@/components/ui/select';
import { Plus, Sparkles } from 'lucide-react';
import { ProcesosList } from '../components/ProcesosList';
import { AsistentePrecontractual } from '../../components/wizard/AsistentePrecontractual';
import { procesoService } from '../../services/procesoService';
import type { CDPDisponible } from '../../types/procesoApi.types';

// ============================================================================
// Componente Principal
// ============================================================================

export function ProcesosContratacionPage() {
    const queryClient = useQueryClient();
    const [selectedCdp, setSelectedCdp] = useState<string>('');
    const [isAsistenteOpen, setIsAsistenteOpen] = useState(false);

    const { data: cdps = [], isLoading: loadingCdps } = useQuery<CDPDisponible[]>({
        queryKey: ['contratacion', 'cdps_disponibles'],
        queryFn: procesoService.getCdpsDisponibles,
        staleTime: 2 * 60 * 1000,
    });

    return (
        <div className="container mx-auto py-6 space-y-6">
            {/* Header */}
            <div className="flex items-center justify-between gap-4 flex-wrap">
                <div>
                    <h1 className="text-3xl font-bold">Procesos de Contratación</h1>
                    <p className="text-muted-foreground mt-1">
                        Gestión de la fase precontractual y procesos de selección
                    </p>
                </div>

                {/* Selector CDP + botón Asistente */}
                <div className="flex items-center gap-2">
                    <Select value={selectedCdp} onValueChange={setSelectedCdp}>
                        <SelectTrigger className="w-60 bg-slate-50 dark:bg-slate-800/50 border-slate-200 dark:border-slate-700">
                            <SelectValue placeholder="Seleccione un CDP" />
                        </SelectTrigger>
                        <SelectContent>
                            {loadingCdps && (
                                <SelectItem value="loading" disabled>Cargando CDPs...</SelectItem>
                            )}
                            {!loadingCdps && cdps.length === 0 && (
                                <SelectItem value="none" disabled>No hay CDPs disponibles</SelectItem>
                            )}
                            {cdps.map((c) => (
                                <SelectItem key={c.id} value={c.id.toString()}>
                                    {c.numero_cdp} — ${parseFloat(c.disponible).toLocaleString('es-CO')}
                                </SelectItem>
                            ))}
                        </SelectContent>
                    </Select>

                    <Button
                        disabled={!selectedCdp}
                        onClick={() => setIsAsistenteOpen(true)}
                    >
                        <Sparkles className="h-4 w-4 mr-2" />
                        Nuevo Proceso
                    </Button>
                </div>
            </div>

            <AsistentePrecontractual
                open={isAsistenteOpen}
                onOpenChange={setIsAsistenteOpen}
                cdpId={selectedCdp ? parseInt(selectedCdp, 10) : null}
                onSuccess={() => {
                    setSelectedCdp('');
                    queryClient.invalidateQueries({ queryKey: ['contratacion', 'cdps_disponibles'] });
                    queryClient.invalidateQueries({ queryKey: ['contratacion', 'procesos'] });
                }}
            />

            {/* Lista de procesos */}
            <ProcesosList enableActions />
        </div>
    );
}
