/**
 * Hook para gestión de períodos de nómina - Migrado a TanStack Query
 * Sistema de Nómina para entidades públicas colombianas
 */

import { useState, useCallback } from 'react';
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import type {
  PeriodoNomina,
  PeriodoNominaListItem,
  PeriodoNominaFilters,
  PeriodoNominaCreateData,
  ResumenPeriodo,
  NominaEmpleadoListItem,
  CalcularNominaData,
} from '../types';
import { periodoNominaService, nominaEmpleadoService } from '../services';

// ==========================================
// Query Key Factory
// ==========================================

export const periodoNominaQueryKeys = {
  all: ['nomina', 'periodos'] as const,
  lists: () => [...periodoNominaQueryKeys.all, 'list'] as const,
  list: (filtros: PeriodoNominaFilters) => [...periodoNominaQueryKeys.lists(), filtros] as const,
  details: () => [...periodoNominaQueryKeys.all, 'detail'] as const,
  detail: (id: number) => [...periodoNominaQueryKeys.details(), id] as const,
  resumen: (id: number) => [...periodoNominaQueryKeys.all, 'resumen', id] as const,
  nominas: (id: number) => [...periodoNominaQueryKeys.all, 'nominas', id] as const,
  comprobanteEgreso: (id: number, tipo: string) => [...periodoNominaQueryKeys.all, 'comprobante-egreso', id, tipo] as const,
};

// ==========================================
// Query Hooks
// ==========================================

export function useListarPeriodos(filters: PeriodoNominaFilters = {}) {
  const queryClient = useQueryClient();
  const [currentFilters, setCurrentFilters] = useState<PeriodoNominaFilters>(filters);

  const query = useQuery({
    queryKey: periodoNominaQueryKeys.list(currentFilters),
    queryFn: () => periodoNominaService.listar(currentFilters),
    staleTime: 5 * 60 * 1000,
    refetchOnWindowFocus: false,
    placeholderData: (prev: unknown) => prev,
  });

  const pagination = {
    page: currentFilters.page || 1,
    page_size: currentFilters.page_size || 10,
    total: query.data?.count ?? 0,
    total_pages: Math.ceil((query.data?.count ?? 0) / (currentFilters.page_size || 10)),
    has_next: !!query.data?.next,
    has_prev: !!query.data?.previous,
  };

  const cambiarPagina = (page: number) => {
    setCurrentFilters(prev => ({ ...prev, page }));
  };

  const cambiarFiltros = (nuevosFiltros: PeriodoNominaFilters) => {
    setCurrentFilters({ ...nuevosFiltros, page: 1 });
  };

  return {
    periodos: query.data?.results ?? [],
    loading: query.isLoading,
    error: query.error ? (query.error instanceof Error ? query.error.message : 'Error al cargar los períodos') : null,
    pagination,
    filters: currentFilters,
    cargarPeriodos: () => { queryClient.invalidateQueries({ queryKey: periodoNominaQueryKeys.lists() }); },
    cambiarPagina,
    cambiarFiltros,
  };
}

export function usePeriodoDetalle(id: number | null) {
  const query = useQuery({
    queryKey: periodoNominaQueryKeys.detail(id!),
    queryFn: () => periodoNominaService.obtener(id!),
    enabled: !!id,
    staleTime: 5 * 60 * 1000,
    refetchOnWindowFocus: false,
  });

  return {
    periodoActual: query.data ?? null,
    loading: query.isLoading,
    error: query.error ? (query.error instanceof Error ? query.error.message : 'Error al cargar el período') : null,
  };
}

export function useResumenPeriodo(id: number | null) {
  const query = useQuery({
    queryKey: periodoNominaQueryKeys.resumen(id!),
    queryFn: () => periodoNominaService.obtenerResumen(id!),
    enabled: !!id,
    staleTime: 5 * 60 * 1000,
    refetchOnWindowFocus: false,
  });

  return {
    resumen: query.data ?? null,
    loading: query.isLoading,
  };
}

export function useNominasEmpleados(periodoId: number | null) {
  const query = useQuery({
    queryKey: periodoNominaQueryKeys.nominas(periodoId!),
    queryFn: () => periodoNominaService.obtenerNominas(periodoId!),
    enabled: !!periodoId,
    staleTime: 5 * 60 * 1000,
    refetchOnWindowFocus: false,
  });

  return {
    nominasEmpleados: query.data ?? [],
    loading: query.isLoading,
  };
}

// ==========================================
// Mutation Hooks
// ==========================================

export function useCrearPeriodo() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (data: PeriodoNominaCreateData) => periodoNominaService.crear(data),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: periodoNominaQueryKeys.lists() });
    },
  });
}

export function useCalcularNomina() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: ({ id, data }: { id: number; data?: CalcularNominaData }) =>
      periodoNominaService.calcular(id, data || {}),
    onSuccess: (_result, { id }) => {
      queryClient.invalidateQueries({ queryKey: periodoNominaQueryKeys.detail(id) });
      queryClient.invalidateQueries({ queryKey: periodoNominaQueryKeys.resumen(id) });
      queryClient.invalidateQueries({ queryKey: periodoNominaQueryKeys.nominas(id) });
    },
  });
}

export function useAprobarNomina() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: ({ id, notas }: { id: number; notas?: string }) =>
      periodoNominaService.aprobar(id, notas),
    onSuccess: (_result, { id }) => {
      queryClient.invalidateQueries({ queryKey: periodoNominaQueryKeys.detail(id) });
      queryClient.invalidateQueries({ queryKey: periodoNominaQueryKeys.lists() });
    },
  });
}

export function useCerrarPeriodo() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: ({ id, notas }: { id: number; notas?: string }) =>
      periodoNominaService.cerrar(id, notas),
    onSuccess: (_result, { id }) => {
      queryClient.invalidateQueries({ queryKey: periodoNominaQueryKeys.detail(id) });
      queryClient.invalidateQueries({ queryKey: periodoNominaQueryKeys.lists() });
    },
  });
}

export function useReabrirPeriodo() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: ({ id, motivo }: { id: number; motivo: string }) =>
      periodoNominaService.reabrir(id, motivo),
    onSuccess: (_result, { id }) => {
      queryClient.invalidateQueries({ queryKey: periodoNominaQueryKeys.detail(id) });
      queryClient.invalidateQueries({ queryKey: periodoNominaQueryKeys.lists() });
    },
  });
}

export function useEliminarPeriodo() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (id: number) => periodoNominaService.eliminar(id),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: periodoNominaQueryKeys.lists() });
    },
  });
}

export function useDescargarDesprendible() {
  return useMutation({
    mutationFn: async (nominaId: number) => {
      const blob = await nominaEmpleadoService.descargarDesprendible(nominaId);
      const url = window.URL.createObjectURL(blob);
      const a = document.createElement('a');
      a.href = url;
      a.download = `desprendible_${nominaId}.pdf`;
      document.body.appendChild(a);
      a.click();
      window.URL.revokeObjectURL(url);
      document.body.removeChild(a);
    },
  });
}

/**
 * Hook para obtener datos del comprobante de egreso de un periodo.
 * Solo se activa cuando el periodo está en estado >= aprobado.
 */
export function useComprobanteEgresoPeriodo(
  periodoId: number | null,
  modo: 'nomina' | 'consolidado' = 'nomina',
  enabled = false,
) {
  return useQuery({
    queryKey: periodoNominaQueryKeys.comprobanteEgreso(periodoId ?? 0, modo),
    queryFn: () => periodoNominaService.comprobanteEgreso(periodoId!, modo),
    enabled: enabled && !!periodoId,
    staleTime: 10 * 60 * 1000,
    refetchOnWindowFocus: false,
  });
}

// ==========================================
// Facade Hook (backwards compatibility)
// ==========================================

export const useNominaPeriodos = (initialFilters: PeriodoNominaFilters = {}) => {
  const queryClient = useQueryClient();
  const listResult = useListarPeriodos(initialFilters);

  // Internal state for periodoActual, resumen, nominasEmpleados
  const [periodoActualId, setPeriodoActualId] = useState<number | null>(null);
  const detalleResult = usePeriodoDetalle(periodoActualId);
  const resumenResult = useResumenPeriodo(periodoActualId);
  const nominasResult = useNominasEmpleados(periodoActualId);

  const crearMutation = useCrearPeriodo();
  const calcularMutation = useCalcularNomina();
  const aprobarMutation = useAprobarNomina();
  const cerrarMutation = useCerrarPeriodo();
  const reabrirMutation = useReabrirPeriodo();
  const eliminarMutation = useEliminarPeriodo();
  const descargarMutation = useDescargarDesprendible();

  const cargarPeriodo = useCallback(async (id: number) => {
    setPeriodoActualId(id);
    await queryClient.invalidateQueries({ queryKey: periodoNominaQueryKeys.detail(id) });
    return queryClient.fetchQuery({
      queryKey: periodoNominaQueryKeys.detail(id),
      queryFn: () => periodoNominaService.obtener(id),
    });
  }, [queryClient]);

  const cargarResumen = useCallback(async (id: number) => {
    setPeriodoActualId(id);
    return queryClient.fetchQuery({
      queryKey: periodoNominaQueryKeys.resumen(id),
      queryFn: () => periodoNominaService.obtenerResumen(id),
    });
  }, [queryClient]);

  const cargarNominasEmpleados = useCallback(async (id: number) => {
    setPeriodoActualId(id);
    return queryClient.fetchQuery({
      queryKey: periodoNominaQueryKeys.nominas(id),
      queryFn: () => periodoNominaService.obtenerNominas(id),
    });
  }, [queryClient]);

  const crearPeriodo = async (data: PeriodoNominaCreateData) => {
    try {
      const periodo = await crearMutation.mutateAsync(data);
      return { success: true, data: periodo };
    } catch (err: unknown) {
      const errorMessage = err instanceof Error ? err.message : 'Error al crear el período';
      return { success: false, error: errorMessage };
    }
  };

  const calcularNomina = async (id: number, data: CalcularNominaData = {}) => {
    try {
      const result = await calcularMutation.mutateAsync({ id, data });
      setPeriodoActualId(id);
      return { success: true, data: result };
    } catch (err: unknown) {
      const errorMessage = err instanceof Error ? err.message : 'Error al calcular la nómina';
      return { success: false, error: errorMessage };
    }
  };

  const aprobarNomina = async (id: number, notas?: string) => {
    try {
      const result = await aprobarMutation.mutateAsync({ id, notas });
      setPeriodoActualId(id);
      return { success: true, data: result };
    } catch (err: unknown) {
      const errorMessage = err instanceof Error ? err.message : 'Error al aprobar la nómina';
      return { success: false, error: errorMessage };
    }
  };

  const cerrarPeriodo = async (id: number, notas?: string) => {
    try {
      const result = await cerrarMutation.mutateAsync({ id, notas });
      setPeriodoActualId(id);
      return { success: true, data: result };
    } catch (err: unknown) {
      const errorMessage = err instanceof Error ? err.message : 'Error al cerrar el período';
      return { success: false, error: errorMessage };
    }
  };

  const reabrirPeriodo = async (id: number, motivo: string) => {
    try {
      const result = await reabrirMutation.mutateAsync({ id, motivo });
      setPeriodoActualId(id);
      return { success: true, data: result };
    } catch (err: unknown) {
      const errorMessage = err instanceof Error ? err.message : 'Error al reabrir el período';
      return { success: false, error: errorMessage };
    }
  };

  const eliminarPeriodo = async (id: number) => {
    try {
      await eliminarMutation.mutateAsync(id);
      return { success: true };
    } catch (err: unknown) {
      const errorMessage = err instanceof Error ? err.message : 'Error al eliminar el período';
      return { success: false, error: errorMessage };
    }
  };

  const descargarDesprendible = async (nominaId: number) => {
    try {
      await descargarMutation.mutateAsync(nominaId);
      return { success: true };
    } catch (err: unknown) {
      const errorMessage = err instanceof Error ? err.message : 'Error al descargar desprendible';
      return { success: false, error: errorMessage };
    }
  };

  const isMutating = crearMutation.isPending || calcularMutation.isPending ||
    aprobarMutation.isPending || cerrarMutation.isPending ||
    reabrirMutation.isPending || eliminarMutation.isPending;

  return {
    // Estado
    periodos: listResult.periodos,
    periodoActual: detalleResult.periodoActual,
    resumen: resumenResult.resumen,
    nominasEmpleados: nominasResult.nominasEmpleados,
    loading: listResult.loading || detalleResult.loading || isMutating,
    error: listResult.error || detalleResult.error,
    pagination: listResult.pagination,
    filters: listResult.filters,
    // Acciones CRUD
    cargarPeriodos: listResult.cargarPeriodos,
    cargarPeriodo,
    crearPeriodo,
    eliminarPeriodo,
    // Acciones de flujo
    calcularNomina,
    aprobarNomina,
    cerrarPeriodo,
    reabrirPeriodo,
    // Consultas
    cargarResumen,
    cargarNominasEmpleados,
    descargarDesprendible,
    // Navegación
    cambiarPagina: listResult.cambiarPagina,
    cambiarFiltros: listResult.cambiarFiltros,
  };
};

// Export type for backwards compatibility
export type { PeriodoNomina as NominaPeriodo } from '../types';
