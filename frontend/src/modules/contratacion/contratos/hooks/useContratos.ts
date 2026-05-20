/**
 * React Query hooks para Contratos
 * Basado en: frontend/src/modules/presupuestal/registros/hooks/useRPs.ts
 */

import { useQuery, useMutation, useQueryClient, type UseQueryResult, type UseMutationResult } from '@tanstack/react-query';
import axios from 'axios';
import { contratoService } from '../services/contratoService';
import type {
  Contrato,
  CrearDesdeRPData,
  CrearDesdeRPResponse,
  CrearContratoData,
  ActualizarContratoData,
  ContratosFilters,
  ContratosPaginatedResponse,
} from '../types/contrato.types';
import { toast } from 'sonner';

function getContratoErrorMessage(error: unknown, fallback: string): string {
  if (axios.isAxiosError(error)) {
    return error.response?.data?.error || error.message || fallback;
  }
  if (error instanceof Error) return error.message;
  return fallback;
}

// ============================================================================
// Query Keys
// ============================================================================

export const CONTRATO_QUERY_KEYS = {
  all: ['contratos'] as const,
  lists: () => [...CONTRATO_QUERY_KEYS.all, 'list'] as const,
  list: (filters?: ContratosFilters) =>
    [...CONTRATO_QUERY_KEYS.lists(), filters] as const,
  details: () => [...CONTRATO_QUERY_KEYS.all, 'detail'] as const,
  detail: (id: number) => [...CONTRATO_QUERY_KEYS.details(), id] as const,
  documentos: (id: number) => [...CONTRATO_QUERY_KEYS.detail(id), 'documentos'] as const,
  estadisticas: (id: number) => [...CONTRATO_QUERY_KEYS.detail(id), 'estadisticas'] as const,
};

// ============================================================================
// Queries
// ============================================================================

/**
 * Hook para listar contratos con filtros
 */
export function useContratos(
  filters?: ContratosFilters
): UseQueryResult<ContratosPaginatedResponse, Error> {
  return useQuery({
    queryKey: CONTRATO_QUERY_KEYS.list(filters),
    queryFn: () => contratoService.list(filters),
    staleTime: 30000, // 30 segundos
  });
}

/**
 * Hook para obtener un contrato específico
 */
export function useContrato(id: number): UseQueryResult<Contrato, Error> {
  return useQuery({
    queryKey: CONTRATO_QUERY_KEYS.detail(id),
    queryFn: () => contratoService.get(id),
    enabled: !!id,
    staleTime: 30000,
  });
}

/**
 * Hook para obtener documentos de un contrato
 */
export function useContratoDocumentos(contratoId: number) {
  return useQuery({
    queryKey: CONTRATO_QUERY_KEYS.documentos(contratoId),
    queryFn: () => contratoService.getDocumentos(contratoId),
    enabled: !!contratoId,
    staleTime: 10000,
  });
}

/**
 * Hook para obtener estadísticas de un contrato
 */
export function useContratoEstadisticas(contratoId: number) {
  return useQuery({
    queryKey: CONTRATO_QUERY_KEYS.estadisticas(contratoId),
    queryFn: () => contratoService.getEstadisticas(contratoId),
    enabled: !!contratoId,
    staleTime: 60000, // 1 minuto
  });
}

// ============================================================================
// Mutations
// ============================================================================

/**
 * Hook para crear contrato desde RP
 */
export function useCrearDesdeRP(): UseMutationResult<
  CrearDesdeRPResponse,
  Error,
  CrearDesdeRPData
> {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: (data: CrearDesdeRPData) => contratoService.crearDesdeRP(data),
    onSuccess: (response) => {
      // Invalidar listas de contratos
      queryClient.invalidateQueries({ queryKey: CONTRATO_QUERY_KEYS.lists() });

      // Toast de éxito
      toast.success(response.message || 'Contrato creado exitosamente desde RP', {
        description: `Número: ${response.data.contrato.numero_contrato}`,
        duration: 5000,
      });
    },
    onError: (error: Error) => {
      toast.error('Error al crear contrato', {
        description: getContratoErrorMessage(error, 'Error al crear contrato desde RP'),
        duration: 5000,
      });
    },
  });
}

/**
 * Hook para crear contrato manual
 */
export function useCrearContrato(): UseMutationResult<Contrato, Error, CrearContratoData> {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: (data: CrearContratoData) => contratoService.create(data),
    onSuccess: (contrato) => {
      queryClient.invalidateQueries({ queryKey: CONTRATO_QUERY_KEYS.lists() });

      toast.success('Contrato creado exitosamente', {
        description: `Número: ${contrato.numero_contrato}`,
      });
    },
    onError: (error: Error) => {
      toast.error('Error al crear contrato', {
        description: getContratoErrorMessage(error, 'Error al crear contrato'),
      });
    },
  });
}

/**
 * Hook para actualizar contrato
 */
export function useActualizarContrato(): UseMutationResult<
  Contrato,
  Error,
  { id: number; data: ActualizarContratoData }
> {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: ({ id, data }: { id: number; data: ActualizarContratoData }) =>
      contratoService.update(id, data),
    onSuccess: (contrato) => {
      // Invalidar detalle específico
      queryClient.invalidateQueries({
        queryKey: CONTRATO_QUERY_KEYS.detail(contrato.id),
      });

      // Invalidar listas
      queryClient.invalidateQueries({ queryKey: CONTRATO_QUERY_KEYS.lists() });

      toast.success('Contrato actualizado exitosamente');
    },
    onError: (error: Error) => {
      toast.error('Error al actualizar contrato', {
        description: getContratoErrorMessage(error, 'Error al actualizar contrato'),
      });
    },
  });
}

/**
 * Hook para actualización parcial (PATCH)
 */
export function usePatchContrato(): UseMutationResult<
  Contrato,
  Error,
  { id: number; data: Partial<ActualizarContratoData> }
> {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: ({ id, data }) => contratoService.patch(id, data),
    onSuccess: (contrato) => {
      queryClient.invalidateQueries({
        queryKey: CONTRATO_QUERY_KEYS.detail(contrato.id),
      });
      queryClient.invalidateQueries({ queryKey: CONTRATO_QUERY_KEYS.lists() });

      toast.success('Contrato actualizado');
    },
    onError: (error: Error) => {
      toast.error('Error al actualizar', {
        description: getContratoErrorMessage(error, 'Error al actualizar contrato'),
      });
    },
  });
}

/**
 * Hook para eliminar contrato
 */
export function useEliminarContrato(): UseMutationResult<void, Error, number> {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: (id: number) => contratoService.delete(id),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: CONTRATO_QUERY_KEYS.lists() });

      toast.success('Contrato eliminado exitosamente');
    },
    onError: (error: Error) => {
      toast.error('Error al eliminar contrato', {
        description: getContratoErrorMessage(error, 'Error al eliminar contrato'),
      });
    },
  });
}

/**
 * Hook para cambiar estado del contrato
 */
export function useCambiarEstadoContrato(): UseMutationResult<
  Contrato,
  Error,
  { id: number; estado: string; observaciones?: string }
> {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: ({ id, estado, observaciones }) =>
      contratoService.cambiarEstado(id, estado, observaciones),
    onSuccess: (contrato) => {
      queryClient.invalidateQueries({
        queryKey: CONTRATO_QUERY_KEYS.detail(contrato.id),
      });
      queryClient.invalidateQueries({ queryKey: CONTRATO_QUERY_KEYS.lists() });

      toast.success('Estado actualizado exitosamente', {
        description: `Nuevo estado: ${contrato.estado}`,
      });
    },
    onError: (error: Error) => {
      toast.error('Error al cambiar estado', {
        description: getContratoErrorMessage(error, 'Error al cambiar estado'),
      });
    },
  });
}

/**
 * Hook para validar RP antes de crear contrato
 */
export function useValidarRP(rpId: number) {
  return useQuery({
    queryKey: ['validar-rp', rpId],
    queryFn: () => contratoService.validarRP(rpId),
    enabled: !!rpId,
    staleTime: 0, // Siempre revalidar
    retry: false,
  });
}
