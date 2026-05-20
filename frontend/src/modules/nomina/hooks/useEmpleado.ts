/**
 * Hook para gestión de detalle de un empleado - Migrado a TanStack Query
 * Sistema de Nómina para entidades públicas colombianas
 */

import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import type {
  Empleado,
  EmpleadoCreateData,
  CambioSalarioData,
  CambioCargoData,
  RetiroEmpleadoData,
  HistoricoSalario,
  HistoricoCargo,
} from '../types';
import { empleadoService } from '../services';
import { empleadosQueryKeys } from './useEmpleados';

// ==========================================
// Query Key Factory
// ==========================================

export const empleadoQueryKeys = {
  detail: (id: number) => ['nomina', 'empleado', id] as const,
  historicoSalarios: (id: number) => ['nomina', 'empleado', id, 'historicoSalarios'] as const,
  historicoCargos: (id: number) => ['nomina', 'empleado', id, 'historicoCargos'] as const,
};

// ==========================================
// Facade Hook (backwards compatibility)
// ==========================================

export const useEmpleado = (id: number | null) => {
  const queryClient = useQueryClient();

  const empleadoQuery = useQuery({
    queryKey: empleadoQueryKeys.detail(id!),
    queryFn: () => empleadoService.obtener(id!),
    enabled: !!id,
    staleTime: 5 * 60 * 1000,
    refetchOnWindowFocus: false,
  });

  const empleado = empleadoQuery.data ?? null;

  const historicoSalariosQuery = useQuery({
    queryKey: empleadoQueryKeys.historicoSalarios(id!),
    queryFn: () => empleadoService.obtenerHistoricoSalarios(id!),
    enabled: !!id && !!empleado,
    staleTime: 5 * 60 * 1000,
    refetchOnWindowFocus: false,
  });

  const historicoCargosQuery = useQuery({
    queryKey: empleadoQueryKeys.historicoCargos(id!),
    queryFn: () => empleadoService.obtenerHistoricoCargos(id!),
    enabled: !!id && !!empleado,
    staleTime: 5 * 60 * 1000,
    refetchOnWindowFocus: false,
  });

  const actualizarMutation = useMutation({
    mutationFn: (data: Partial<EmpleadoCreateData>) =>
      empleadoService.actualizar(id!, data),
    onSuccess: () => {
      if (id) {
        queryClient.invalidateQueries({ queryKey: empleadoQueryKeys.detail(id) });
        queryClient.invalidateQueries({ queryKey: empleadosQueryKeys.lists() });
      }
    },
  });

  const cambiarSalarioMutation = useMutation({
    mutationFn: (data: CambioSalarioData) => empleadoService.cambiarSalario(id!, data),
    onSuccess: () => {
      if (id) {
        queryClient.invalidateQueries({ queryKey: empleadoQueryKeys.detail(id) });
        queryClient.invalidateQueries({ queryKey: empleadoQueryKeys.historicoSalarios(id) });
        queryClient.invalidateQueries({ queryKey: empleadosQueryKeys.lists() });
      }
    },
  });

  const cambiarCargoMutation = useMutation({
    mutationFn: (data: CambioCargoData) => empleadoService.cambiarCargo(id!, data),
    onSuccess: () => {
      if (id) {
        queryClient.invalidateQueries({ queryKey: empleadoQueryKeys.detail(id) });
        queryClient.invalidateQueries({ queryKey: empleadoQueryKeys.historicoCargos(id) });
        queryClient.invalidateQueries({ queryKey: empleadosQueryKeys.lists() });
      }
    },
  });

  const retirarMutation = useMutation({
    mutationFn: (data: RetiroEmpleadoData) => empleadoService.retirar(id!, data),
    onSuccess: () => {
      if (id) {
        queryClient.invalidateQueries({ queryKey: empleadoQueryKeys.detail(id) });
        queryClient.invalidateQueries({ queryKey: empleadosQueryKeys.lists() });
      }
    },
  });

  const reactivarMutation = useMutation({
    mutationFn: ({ fecha, motivo }: { fecha: string; motivo?: string }) =>
      empleadoService.reactivar(id!, { fecha_reactivacion: fecha, motivo }),
    onSuccess: () => {
      if (id) {
        queryClient.invalidateQueries({ queryKey: empleadoQueryKeys.detail(id) });
        queryClient.invalidateQueries({ queryKey: empleadosQueryKeys.lists() });
      }
    },
  });

  // Wrapper functions to maintain old API
  const cargarEmpleado = async (empleadoId: number) => {
    return queryClient.fetchQuery({
      queryKey: empleadoQueryKeys.detail(empleadoId),
      queryFn: () => empleadoService.obtener(empleadoId),
    });
  };

  const actualizarEmpleado = async (data: Partial<EmpleadoCreateData>) => {
    if (!id) return { success: false, error: 'No hay empleado cargado' };
    try {
      const result = await actualizarMutation.mutateAsync(data);
      return { success: true, data: result };
    } catch (err: unknown) {
      const errorMessage = err instanceof Error ? err.message : 'Error al actualizar el empleado';
      return { success: false, error: errorMessage };
    }
  };

  const cambiarSalario = async (data: CambioSalarioData) => {
    if (!id) return { success: false, error: 'No hay empleado cargado' };
    try {
      const result = await cambiarSalarioMutation.mutateAsync(data);
      return { success: true, data: result };
    } catch (err: unknown) {
      const errorMessage = err instanceof Error ? err.message : 'Error al cambiar el salario';
      return { success: false, error: errorMessage };
    }
  };

  const cambiarCargo = async (data: CambioCargoData) => {
    if (!id) return { success: false, error: 'No hay empleado cargado' };
    try {
      const result = await cambiarCargoMutation.mutateAsync(data);
      return { success: true, data: result };
    } catch (err: unknown) {
      const errorMessage = err instanceof Error ? err.message : 'Error al cambiar el cargo';
      return { success: false, error: errorMessage };
    }
  };

  const retirar = async (data: RetiroEmpleadoData) => {
    if (!id) return { success: false, error: 'No hay empleado cargado' };
    try {
      const result = await retirarMutation.mutateAsync(data);
      return { success: true, data: result };
    } catch (err: unknown) {
      const errorMessage = err instanceof Error ? err.message : 'Error al retirar el empleado';
      return { success: false, error: errorMessage };
    }
  };

  const reactivar = async (fecha: string, motivo?: string) => {
    if (!id) return { success: false, error: 'No hay empleado cargado' };
    try {
      const result = await reactivarMutation.mutateAsync({ fecha, motivo });
      return { success: true, data: result };
    } catch (err: unknown) {
      const errorMessage = err instanceof Error ? err.message : 'Error al reactivar el empleado';
      return { success: false, error: errorMessage };
    }
  };

  const cargarHistoricoSalarios = async () => {
    if (!id) return;
    queryClient.invalidateQueries({ queryKey: empleadoQueryKeys.historicoSalarios(id) });
  };

  const cargarHistoricoCargos = async () => {
    if (!id) return;
    queryClient.invalidateQueries({ queryKey: empleadoQueryKeys.historicoCargos(id) });
  };

  const isMutating = actualizarMutation.isPending || cambiarSalarioMutation.isPending ||
    cambiarCargoMutation.isPending || retirarMutation.isPending || reactivarMutation.isPending;

  return {
    // Estado
    empleado,
    historicoSalarios: (empleado?.historico_salarios ?? historicoSalariosQuery.data ?? []) as HistoricoSalario[],
    historicoCargos: (empleado?.historico_cargos ?? historicoCargosQuery.data ?? []) as HistoricoCargo[],
    loading: empleadoQuery.isLoading || isMutating,
    error: empleadoQuery.error
      ? (empleadoQuery.error instanceof Error ? empleadoQuery.error.message : 'Error al cargar el empleado')
      : null,
    // Acciones
    cargarEmpleado,
    actualizarEmpleado,
    cambiarSalario,
    cambiarCargo,
    retirar,
    reactivar,
    cargarHistoricoSalarios,
    cargarHistoricoCargos,
  };
};
