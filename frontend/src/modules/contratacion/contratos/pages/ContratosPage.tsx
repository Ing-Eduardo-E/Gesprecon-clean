/**
 * Página principal del módulo de contratos
 * Lista de contratos con botón de crear desde RP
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
import { Plus } from 'lucide-react';
import { ContratosList } from '../components/ContratosList';
import { CrearDesdeRPModal } from '../components/CrearDesdeRPModal';
import { procesoService } from '../../services/procesoService';
import type { RPDisponible } from '../../types/procesoApi.types';

// ============================================================================
// Componente Principal
// ============================================================================

export function ContratosPage() {
  const queryClient = useQueryClient();
  const [selectedRp, setSelectedRp] = useState<string>('');
  const [isModalOpen, setIsModalOpen] = useState(false);

  const { data: rps = [], isLoading: loadingRps } = useQuery<RPDisponible[]>({
    queryKey: ['contratacion', 'rps_disponibles'],
    queryFn: procesoService.getRpsDisponibles,
    staleTime: 2 * 60 * 1000,
  });

  const rpSeleccionado = rps.find((r) => r.id.toString() === selectedRp);

  return (
    <div className="container mx-auto py-6 space-y-6">
      {/* Header */}
      <div className="flex items-center justify-between gap-4 flex-wrap">
        <div>
          <h1 className="text-3xl font-bold">Contratos</h1>
          <p className="text-muted-foreground mt-1">
            Gestión de contratos públicos según normativa colombiana
          </p>
        </div>

        {/* Selector RP + botón Nuevo Contrato */}
        <div className="flex items-center gap-2">
          <Select value={selectedRp} onValueChange={setSelectedRp}>
            <SelectTrigger className="w-60 bg-slate-50 dark:bg-slate-800/50 border-slate-200 dark:border-slate-700">
              <SelectValue placeholder="Seleccione un RP" />
            </SelectTrigger>
            <SelectContent>
              {loadingRps && (
                <SelectItem value="loading" disabled>Cargando RPs...</SelectItem>
              )}
              {!loadingRps && rps.length === 0 && (
                <SelectItem value="none" disabled>No hay RPs disponibles</SelectItem>
              )}
              {rps.map((r) => (
                <SelectItem key={r.id} value={r.id.toString()}>
                  {r.numero_rp} — ${parseFloat(r.disponible).toLocaleString('es-CO')}
                </SelectItem>
              ))}
            </SelectContent>
          </Select>

          <Button
            disabled={!selectedRp}
            onClick={() => setIsModalOpen(true)}
          >
            <Plus className="h-4 w-4 mr-2" />
            Nuevo Contrato
          </Button>
        </div>
      </div>

      {rpSeleccionado && (
        <CrearDesdeRPModal
          open={isModalOpen}
          onOpenChange={(open) => {
            setIsModalOpen(open);
            if (!open) {
              setSelectedRp('');
              queryClient.invalidateQueries({ queryKey: ['contratacion', 'rps_disponibles'] });
              queryClient.invalidateQueries({ queryKey: ['contratacion', 'contratos'] });
            }
          }}
          rpId={rpSeleccionado.id}
          rpNumero={rpSeleccionado.numero_rp}
          rpValor={rpSeleccionado.disponible}
        />
      )}

      {/* Lista de contratos */}
      <ContratosList enableActions />
    </div>
  );
}
