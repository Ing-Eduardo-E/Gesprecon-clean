/**
 * Hook para gestión de novedades de nómina - Migrado a TanStack Query
 * Sistema de Nómina para entidades públicas colombianas
 */

import { useState } from 'react';
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import type {
  NovedadListItem,
  NovedadFilters,
  NovedadCreateData,
} from '../types';
import { novedadService } from '../services';

// ==========================================
// Query Key Factory
// ==========================================

export const novedadesQueryKeys = {
  all: ['nomina', 'novedades'] as const,
  lists: () => [...novedadesQueryKeys.all, 'list'] as const,
  list: (filtros: NovedadFilters) => [...novedadesQueryKeys.lists(), filtros] as const,
};

// ==========================================
// Facade Hook (backwards compatibility)
// ==========================================

export const useNovedades = (initialFilters: NovedadFilters = {}) => {
  const queryClient = useQueryClient();
  const [filters, setFilters] = useState<NovedadFilters>(initialFilters);

  const query = useQuery({
    queryKey: novedadesQueryKeys.list(filters),
    queryFn: () => novedadService.listar(filters),
    staleTime: 5 * 60 * 1000,
    refetchOnWindowFocus: false,
    placeholderData: (prev: unknown) => prev,
  });

  const crearMutation = useMutation({
    mutationFn: (data: NovedadCreateData) => novedadService.crear(data),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: novedadesQueryKeys.lists() });
    },
  });

  const actualizarMutation = useMutation({
    mutationFn: ({ id, data }: { id: number; data: Partial<NovedadCreateData> }) =>
      novedadService.actualizar(id, data),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: novedadesQueryKeys.lists() });
    },
  });

  const eliminarMutation = useMutation({
    mutationFn: (id: number) => novedadService.eliminar(id),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: novedadesQueryKeys.lists() });
    },
  });

  const aprobarMutation = useMutation({
    mutationFn: ({ id, observaciones }: { id: number; observaciones?: string }) =>
      novedadService.aprobar(id, observaciones),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: novedadesQueryKeys.lists() });
    },
  });

  const rechazarMutation = useMutation({
    mutationFn: ({ id, motivo }: { id: number; motivo: string }) =>
      novedadService.rechazar(id, motivo),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: novedadesQueryKeys.lists() });
    },
  });

  const pagination = {
    page: filters.page || 1,
    page_size: filters.page_size || 10,
    total: query.data?.count ?? 0,
    total_pages: Math.ceil((query.data?.count ?? 0) / (filters.page_size || 10)),
    has_next: !!query.data?.next,
    has_prev: !!query.data?.previous,
  };

  // Wrapper functions to maintain old API
  const cargarNovedades = () => {
    queryClient.invalidateQueries({ queryKey: novedadesQueryKeys.lists() });
  };

  const crearNovedad = async (data: NovedadCreateData) => {
    try {
      const novedad = await crearMutation.mutateAsync(data);
      return { success: true, data: novedad };
    } catch (err: unknown) {
      const errorMessage = err instanceof Error ? err.message : 'Error al crear la novedad';
      return { success: false, error: errorMessage };
    }
  };

  const actualizarNovedad = async (id: number, data: Partial<NovedadCreateData>) => {
    try {
      const novedad = await actualizarMutation.mutateAsync({ id, data });
      return { success: true, data: novedad };
    } catch (err: unknown) {
      const errorMessage = err instanceof Error ? err.message : 'Error al actualizar la novedad';
      return { success: false, error: errorMessage };
    }
  };

  const eliminarNovedad = async (id: number) => {
    try {
      await eliminarMutation.mutateAsync(id);
      return { success: true };
    } catch (err: unknown) {
      const errorMessage = err instanceof Error ? err.message : 'Error al eliminar la novedad';
      return { success: false, error: errorMessage };
    }
  };

  const aprobarNovedad = async (id: number, observaciones?: string) => {
    try {
      const result = await aprobarMutation.mutateAsync({ id, observaciones });
      return { success: true, data: result };
    } catch (err: unknown) {
      const errorMessage = err instanceof Error ? err.message : 'Error al aprobar la novedad';
      return { success: false, error: errorMessage };
    }
  };

  const rechazarNovedad = async (id: number, motivo: string) => {
    try {
      const result = await rechazarMutation.mutateAsync({ id, motivo });
      return { success: true, data: result };
    } catch (err: unknown) {
      const errorMessage = err instanceof Error ? err.message : 'Error al rechazar la novedad';
      return { success: false, error: errorMessage };
    }
  };

  const cambiarPagina = (page: number) => {
    setFilters(prev => ({ ...prev, page }));
  };

  const cambiarFiltros = (nuevosFiltros: NovedadFilters) => {
    setFilters({ ...nuevosFiltros, page: 1 });
  };

  const isMutating = crearMutation.isPending || actualizarMutation.isPending ||
    eliminarMutation.isPending || aprobarMutation.isPending || rechazarMutation.isPending;

  return {
    // Estado
    novedades: query.data?.results ?? [],
    loading: query.isLoading || isMutating,
    error: query.error ? (query.error instanceof Error ? query.error.message : 'Error al cargar las novedades') : null,
    pagination,
    filters,
    // Acciones CRUD
    cargarNovedades,
    crearNovedad,
    actualizarNovedad,
    eliminarNovedad,
    // Acciones de aprobación
    aprobarNovedad,
    rechazarNovedad,
    // Navegación
    cambiarPagina,
    cambiarFiltros,
  };
};
