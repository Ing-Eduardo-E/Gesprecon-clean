/**
 * Hook para mutaciones de empleado (crear/actualizar) - Migrado a TanStack Query
 */
import { useMutation, useQueryClient } from '@tanstack/react-query';
import type { EmpleadoCreateData } from '../types';
import { empleadoService } from '../services';
import { empleadosQueryKeys } from './useEmpleados';
import { empleadoQueryKeys } from './useEmpleado';

export const useEmpleadoMutation = () => {
  const queryClient = useQueryClient();

  const crearMutation = useMutation({
    mutationFn: (data: EmpleadoCreateData) => empleadoService.crear(data),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: empleadosQueryKeys.lists() });
    },
  });

  const actualizarMutation = useMutation({
    mutationFn: ({ id, data }: { id: number; data: Partial<EmpleadoCreateData> }) =>
      empleadoService.actualizar(id, data),
    onSuccess: (_result, { id }) => {
      queryClient.invalidateQueries({ queryKey: empleadosQueryKeys.lists() });
      queryClient.invalidateQueries({ queryKey: empleadoQueryKeys.detail(id) });
    },
  });

  const crear = async (data: EmpleadoCreateData) => {
    try {
      const empleado = await crearMutation.mutateAsync(data);
      return { success: true, data: empleado };
    } catch (err: unknown) {
      const errorMessage = err instanceof Error ? err.message : 'Error al crear el empleado';
      return { success: false, error: errorMessage };
    }
  };

  const actualizar = async (id: number, data: Partial<EmpleadoCreateData>) => {
    try {
      const empleado = await actualizarMutation.mutateAsync({ id, data });
      return { success: true, data: empleado };
    } catch (err: unknown) {
      // Intentar extraer el mensaje de error real de la respuesta del API
      let errorMessage = 'Error al actualizar el empleado';
      if (err && typeof err === 'object' && 'response' in err) {
        const response = (err as Record<string, unknown>).response as Record<string, unknown> | undefined;
        if (response?.data) {
          const data = response.data;
          if (typeof data === 'string') {
            errorMessage = data;
          } else if (data && typeof data === 'object' && 'detail' in data) {
            errorMessage = String((data as Record<string, unknown>).detail);
          } else if (data && typeof data === 'object' && 'error' in data) {
            errorMessage = String((data as Record<string, unknown>).error);
          } else if (data && typeof data === 'object') {
            const fieldErrors = Object.entries(data as Record<string, unknown>)
              .map(([field, msgs]) => `${field}: ${Array.isArray(msgs) ? msgs.join(', ') : msgs}`)
              .join(' | ');
            errorMessage = fieldErrors || errorMessage;
          }
        }
      } else if (err instanceof Error) {
        errorMessage = err.message;
      }
      return { success: false, error: errorMessage };
    }
  };

  return {
    crear,
    actualizar,
    loading: crearMutation.isPending || actualizarMutation.isPending,
    error: (crearMutation.error || actualizarMutation.error)
      ? ((crearMutation.error || actualizarMutation.error) instanceof Error
        ? (crearMutation.error || actualizarMutation.error)!.message
        : 'Error')
      : null,
  };
};
