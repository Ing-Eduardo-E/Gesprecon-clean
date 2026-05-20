/**
 * Hook para gestión de lista de empleados - Migrado a TanStack Query
 * Sistema de Nómina para entidades públicas colombianas
 */

import { useState } from 'react';
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import type {
  EmpleadoListItem,
  EmpleadoFilters,
  EmpleadoCreateData,
  CambioSalarioData,
  CambioCargoData,
  RetiroEmpleadoData,
} from '../types';
import { empleadoService } from '../services';

// ==========================================
// Query Key Factory
// ==========================================

export const empleadosQueryKeys = {
  all: ['nomina', 'empleados'] as const,
  lists: () => [...empleadosQueryKeys.all, 'list'] as const,
  list: (filtros: EmpleadoFilters) => [...empleadosQueryKeys.lists(), filtros] as const,
  details: () => [...empleadosQueryKeys.all, 'detail'] as const,
  detail: (id: number) => [...empleadosQueryKeys.details(), id] as const,
};

// ==========================================
// Individual Mutation Hooks
// ==========================================

export function useCrearEmpleado() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (data: EmpleadoCreateData) => empleadoService.crear(data),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: empleadosQueryKeys.lists() });
    },
  });
}

export function useActualizarEmpleado() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: ({ id, data }: { id: number; data: Partial<EmpleadoCreateData> }) =>
      empleadoService.actualizar(id, data),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: empleadosQueryKeys.lists() });
      queryClient.invalidateQueries({ queryKey: empleadosQueryKeys.details() });
    },
  });
}

export function useEliminarEmpleado() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (id: number) => empleadoService.eliminar(id),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: empleadosQueryKeys.lists() });
    },
  });
}

// ==========================================
// Facade Hook (backwards compatibility)
// ==========================================

export const useEmpleados = (initialFilters: EmpleadoFilters = {}) => {
  const queryClient = useQueryClient();
  const [filters, setFilters] = useState<EmpleadoFilters>(initialFilters);

  const query = useQuery({
    queryKey: empleadosQueryKeys.list(filters),
    queryFn: () => empleadoService.listar(filters),
    staleTime: 5 * 60 * 1000,
    refetchOnWindowFocus: false,
    placeholderData: (prev: unknown) => prev,
  });

  const crearMutation = useCrearEmpleado();
  const actualizarMutation = useActualizarEmpleado();
  const eliminarMutation = useEliminarEmpleado();

  const pagination = {
    page: filters.page || 1,
    page_size: filters.page_size || 10,
    total: query.data?.count ?? 0,
    total_pages: Math.ceil((query.data?.count ?? 0) / (filters.page_size || 10)),
    has_next: !!query.data?.next,
    has_prev: !!query.data?.previous,
  };

  const cargarEmpleados = () => {
    queryClient.invalidateQueries({ queryKey: empleadosQueryKeys.lists() });
  };

  const crearEmpleado = async (data: EmpleadoCreateData) => {
    try {
      const empleado = await crearMutation.mutateAsync(data);
      return { success: true, data: empleado };
    } catch (err: unknown) {
      const errorMessage = err instanceof Error ? err.message : 'Error al crear el empleado';
      return { success: false, error: errorMessage };
    }
  };

  const actualizarEmpleado = async (id: number, data: Partial<EmpleadoCreateData>) => {
    try {
      const empleado = await actualizarMutation.mutateAsync({ id, data });
      return { success: true, data: empleado };
    } catch (err: unknown) {
      const errorMessage = err instanceof Error ? err.message : 'Error al actualizar el empleado';
      return { success: false, error: errorMessage };
    }
  };

  const eliminarEmpleado = async (id: number) => {
    try {
      await eliminarMutation.mutateAsync(id);
      return { success: true };
    } catch (err: unknown) {
      const errorMessage = err instanceof Error ? err.message : 'Error al eliminar el empleado';
      return { success: false, error: errorMessage };
    }
  };

  const cambiarSalario = async (id: number, data: CambioSalarioData) => {
    try {
      const result = await empleadoService.cambiarSalario(id, data);
      queryClient.invalidateQueries({ queryKey: empleadosQueryKeys.lists() });
      return { success: true, data: result };
    } catch (err: unknown) {
      const errorMessage = err instanceof Error ? err.message : 'Error al cambiar el salario';
      return { success: false, error: errorMessage };
    }
  };

  const cambiarCargo = async (id: number, data: CambioCargoData) => {
    try {
      const result = await empleadoService.cambiarCargo(id, data);
      queryClient.invalidateQueries({ queryKey: empleadosQueryKeys.lists() });
      return { success: true, data: result };
    } catch (err: unknown) {
      const errorMessage = err instanceof Error ? err.message : 'Error al cambiar el cargo';
      return { success: false, error: errorMessage };
    }
  };

  const retirarEmpleado = async (id: number, data: RetiroEmpleadoData) => {
    try {
      const result = await empleadoService.retirar(id, data);
      queryClient.invalidateQueries({ queryKey: empleadosQueryKeys.lists() });
      return { success: true, data: result };
    } catch (err: unknown) {
      const errorMessage = err instanceof Error ? err.message : 'Error al retirar el empleado';
      return { success: false, error: errorMessage };
    }
  };

  const reactivarEmpleado = async (id: number, fecha: string, motivo?: string) => {
    try {
      const result = await empleadoService.reactivar(id, { fecha_reactivacion: fecha, motivo });
      queryClient.invalidateQueries({ queryKey: empleadosQueryKeys.lists() });
      return { success: true, data: result };
    } catch (err: unknown) {
      const errorMessage = err instanceof Error ? err.message : 'Error al reactivar el empleado';
      return { success: false, error: errorMessage };
    }
  };

  const cambiarPagina = (page: number) => {
    setFilters(prev => ({ ...prev, page }));
  };

  const cambiarFiltros = (nuevosFiltros: EmpleadoFilters) => {
    setFilters({ ...nuevosFiltros, page: 1 });
  };

  const isMutating = crearMutation.isPending || actualizarMutation.isPending || eliminarMutation.isPending;

  return {
    // Estado
    empleados: query.data?.results ?? [],
    // Alias for EmpleadoSelector which uses { data, isLoading }
    data: query.data?.results ?? [],
    isLoading: query.isLoading,
    loading: query.isLoading || isMutating,
    error: query.error ? (query.error instanceof Error ? query.error.message : 'Error al cargar los empleados') : null,
    pagination,
    filters,
    // Acciones CRUD
    cargarEmpleados,
    crearEmpleado,
    actualizarEmpleado,
    eliminarEmpleado,
    // Acciones especiales
    cambiarSalario,
    cambiarCargo,
    retirarEmpleado,
    reactivarEmpleado,
    // Navegación
    cambiarPagina,
    cambiarFiltros,
  };
};
