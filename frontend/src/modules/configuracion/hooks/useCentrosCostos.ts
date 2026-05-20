import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { toast } from 'sonner';
import { centrosCostosService } from '../services/centrosCostosService';
import type {
  CentroCostoCatalogoRaw,
  GuardarDistribucionPayload,
  CopiarVigenciaPayload,
} from '../types/centrosCostos.types';

/** Hook para obtener el catalogo completo de centros de costo */
export function useCentrosCostoCatalogo(tipo: 'PUBLICA' | 'EICE' = 'PUBLICA') {
  return useQuery<CentroCostoCatalogoRaw[]>({
    queryKey: ['centrosCostoCatalogo', tipo],
    queryFn: () => centrosCostosService.getCentrosPorTipoEntidad(tipo),
    staleTime: 10 * 60 * 1000,
  });
}

/** Hook para obtener solo los centros de servicio publico (ACU, ALC, ASE) */
export function useServiciosPublicos() {
  return useQuery<CentroCostoCatalogoRaw[]>({
    queryKey: ['centrosCostoCatalogo', 'servicios-publicos'],
    queryFn: () => centrosCostosService.getServiciosPublicos(),
    staleTime: 10 * 60 * 1000,
  });
}

/** Hook para obtener la distribucion de porcentajes de una vigencia */
export function useDistribucionVigencia(vigenciaId: number | undefined | null) {
  return useQuery({
    queryKey: ['distribucionCentrosCosto', vigenciaId],
    queryFn: () => centrosCostosService.getDistribucionVigencia(vigenciaId!),
    enabled: vigenciaId != null && vigenciaId > 0,
    staleTime: 5 * 60 * 1000,
  });
}

/** Mutation para guardar la distribucion */
export function useGuardarDistribucion() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (payload: GuardarDistribucionPayload) =>
      centrosCostosService.guardarDistribucion(payload),
    onSuccess: (_data, variables) => {
      qc.invalidateQueries({ queryKey: ['distribucionCentrosCosto', variables.vigencia_id] });
      toast.success('Distribucion guardada correctamente');
    },
    onError: (err: Error) => {
      toast.error('Error al guardar: ' + err.message);
    },
  });
}

/** Mutation para copiar la distribucion de una vigencia anterior */
export function useCopiarDistribucionVigencia() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (payload: CopiarVigenciaPayload) =>
      centrosCostosService.copiarDeVigencia(payload),
    onSuccess: (_data, variables) => {
      qc.invalidateQueries({
        queryKey: ['distribucionCentrosCosto', variables.vigencia_destino_id],
      });
      toast.success('Configuracion copiada correctamente');
    },
    onError: (err: Error) => {
      toast.error('Error al copiar: ' + err.message);
    },
  });
}
