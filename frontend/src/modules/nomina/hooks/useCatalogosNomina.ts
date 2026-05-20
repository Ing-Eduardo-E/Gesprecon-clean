/**
 * Hook para gestionar los catálogos del módulo de Nómina - Migrado a TanStack Query
 * Sistema de Nómina para entidades públicas colombianas
 */
import { useCallback, useMemo } from 'react';
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { useVigenciaContext } from '@/contexts/VigenciaContextDefinition';
import {
  epsService,
  fondoPensionService,
  fondoCesantiasService,
  cajaCompensacionService,
  arlService,
  bancoNominaService,
  configuracionNominaService,
  parametrosAnualesService,
} from '../services';
import type {
  EPS,
  FondoPension,
  FondoCesantias,
  CajaCompensacion,
  ARL,
  BancoNomina,
  ConfiguracionNomina,
  ParametrosAnuales,
} from '../types';

// ==========================================
// Query Key Factory
// ==========================================

export const catalogosNominaQueryKeys = {
  all: ['nomina', 'catalogos'] as const,
  eps: () => [...catalogosNominaQueryKeys.all, 'eps'] as const,
  fondosPension: () => [...catalogosNominaQueryKeys.all, 'fondosPension'] as const,
  fondosCesantias: () => [...catalogosNominaQueryKeys.all, 'fondosCesantias'] as const,
  cajasCompensacion: () => [...catalogosNominaQueryKeys.all, 'cajasCompensacion'] as const,
  arl: () => [...catalogosNominaQueryKeys.all, 'arl'] as const,
  bancos: () => [...catalogosNominaQueryKeys.all, 'bancos'] as const,
  configuracion: () => [...catalogosNominaQueryKeys.all, 'configuracion'] as const,
  parametrosAnuales: (anio: number) => [...catalogosNominaQueryKeys.all, 'parametrosAnuales', anio] as const,
};

const CATALOG_STALE_TIME = 30 * 60 * 1000; // 30 minutes

// ==========================================
// Helper to extract results from paginated or array responses
// ==========================================

function extractResults<T>(response: { results?: T[] } | T[]): T[] {
  if (Array.isArray(response)) return response;
  return response.results || [];
}

// ==========================================
// Individual Query Hooks
// ==========================================

export function useEpsQuery(enabled = true) {
  return useQuery({
    queryKey: catalogosNominaQueryKeys.eps(),
    queryFn: async () => extractResults<EPS>(await epsService.listar()),
    staleTime: CATALOG_STALE_TIME,
    refetchOnWindowFocus: false,
    enabled,
  });
}

export function useFondosPensionQuery(enabled = true) {
  return useQuery({
    queryKey: catalogosNominaQueryKeys.fondosPension(),
    queryFn: async () => extractResults<FondoPension>(await fondoPensionService.listar()),
    staleTime: CATALOG_STALE_TIME,
    refetchOnWindowFocus: false,
    enabled,
  });
}

export function useFondosCesantiasQuery(enabled = true) {
  return useQuery({
    queryKey: catalogosNominaQueryKeys.fondosCesantias(),
    queryFn: async () => extractResults<FondoCesantias>(await fondoCesantiasService.listar()),
    staleTime: CATALOG_STALE_TIME,
    refetchOnWindowFocus: false,
    enabled,
  });
}

export function useCajasCompensacionQuery(enabled = true) {
  return useQuery({
    queryKey: catalogosNominaQueryKeys.cajasCompensacion(),
    queryFn: async () => extractResults<CajaCompensacion>(await cajaCompensacionService.listar()),
    staleTime: CATALOG_STALE_TIME,
    refetchOnWindowFocus: false,
    enabled,
  });
}

export function useArlQuery(enabled = true) {
  return useQuery({
    queryKey: catalogosNominaQueryKeys.arl(),
    queryFn: async () => extractResults<ARL>(await arlService.listar()),
    staleTime: CATALOG_STALE_TIME,
    refetchOnWindowFocus: false,
    enabled,
  });
}

export function useBancosQuery(enabled = true) {
  return useQuery({
    queryKey: catalogosNominaQueryKeys.bancos(),
    queryFn: async () => extractResults<BancoNomina>(await bancoNominaService.listar()),
    staleTime: CATALOG_STALE_TIME,
    refetchOnWindowFocus: false,
    enabled,
  });
}

export function useConfiguracionNominaQuery(enabled = true) {
  return useQuery({
    queryKey: catalogosNominaQueryKeys.configuracion(),
    queryFn: () => configuracionNominaService.obtener(),
    staleTime: CATALOG_STALE_TIME,
    refetchOnWindowFocus: false,
    enabled,
  });
}

export function useParametrosAnualesQuery(anio?: number, enabled = true) {
  const { vigenciaActual } = useVigenciaContext();
  // Usa el año explícito si se pasa; si no, toma el año de la vigencia fiscal activa
  const currentYear = anio ?? vigenciaActual?.anio;
  return useQuery({
    queryKey: catalogosNominaQueryKeys.parametrosAnuales(currentYear ?? 0),
    queryFn: () => parametrosAnualesService.obtenerVigentes(currentYear),
    staleTime: CATALOG_STALE_TIME,
    refetchOnWindowFocus: false,
    // No ejecutar si no hay año disponible (ni explícito ni de vigencia)
    enabled: enabled && !!currentYear,
  });
}

// ==========================================
// Mutation Hook
// ==========================================

export function useActualizarConfiguracion() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (data: Partial<ConfiguracionNomina>) => configuracionNominaService.actualizar(data),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: catalogosNominaQueryKeys.configuracion() });
    },
  });
}

// ==========================================
// Facade Hook (backwards compatibility)
// ==========================================

export const useCatalogosNomina = (autoLoad: boolean = true) => {
  const queryClient = useQueryClient();

  // All catalog queries
  const epsQuery = useEpsQuery(autoLoad);
  const pensionQuery = useFondosPensionQuery(autoLoad);
  const cesantiasQuery = useFondosCesantiasQuery(autoLoad);
  const cajasQuery = useCajasCompensacionQuery(autoLoad);
  const arlQuery = useArlQuery(autoLoad);
  const bancosQuery = useBancosQuery(autoLoad);
  const configQuery = useConfiguracionNominaQuery(autoLoad);
  const parametrosQuery = useParametrosAnualesQuery(undefined, autoLoad);
  const configMutation = useActualizarConfiguracion();

  // Extracted data
  const eps = epsQuery.data ?? [];
  const fondosPension = pensionQuery.data ?? [];
  const fondosCesantias = cesantiasQuery.data ?? [];
  const cajasCompensacion = cajasQuery.data ?? [];
  const arl = arlQuery.data ?? [];
  const bancos = bancosQuery.data ?? [];
  const configuracion = configQuery.data ?? null;
  const parametrosAnuales = parametrosQuery.data ?? null;

  // Combined loading states
  const loading = epsQuery.isLoading || pensionQuery.isLoading || cesantiasQuery.isLoading ||
    cajasQuery.isLoading || arlQuery.isLoading || bancosQuery.isLoading ||
    configQuery.isLoading || parametrosQuery.isLoading;

  const error = epsQuery.error || pensionQuery.error || cesantiasQuery.error ||
    cajasQuery.error || arlQuery.error || bancosQuery.error ||
    configQuery.error || parametrosQuery.error;
  const errorMessage = error ? (error instanceof Error ? error.message : 'Error al cargar catálogos') : null;

  // Catalogos object
  const catalogos = useMemo(() => ({
    eps,
    fondosPension,
    fondosCesantias,
    cajasCompensacion,
    arl,
    bancos,
    configuracion,
    parametrosAnuales,
    // Aliases UPPERCASE para compatibilidad con componentes legacy
    EPS: eps,
    PENSION: fondosPension,
    CESANTIAS: fondosCesantias,
    CAJA: cajasCompensacion,
    ARL: arl,
    BANCO: bancos,
  }), [eps, fondosPension, fondosCesantias, cajasCompensacion, arl, bancos, configuracion, parametrosAnuales]);

  // Refresh functions (invalidate queries)
  const cargarEps = useCallback(async () => {
    await queryClient.invalidateQueries({ queryKey: catalogosNominaQueryKeys.eps() });
  }, [queryClient]);

  const cargarFondosPension = useCallback(async () => {
    await queryClient.invalidateQueries({ queryKey: catalogosNominaQueryKeys.fondosPension() });
  }, [queryClient]);

  const cargarFondosCesantias = useCallback(async () => {
    await queryClient.invalidateQueries({ queryKey: catalogosNominaQueryKeys.fondosCesantias() });
  }, [queryClient]);

  const cargarCajasCompensacion = useCallback(async () => {
    await queryClient.invalidateQueries({ queryKey: catalogosNominaQueryKeys.cajasCompensacion() });
  }, [queryClient]);

  const cargarArl = useCallback(async () => {
    await queryClient.invalidateQueries({ queryKey: catalogosNominaQueryKeys.arl() });
  }, [queryClient]);

  const cargarBancos = useCallback(async () => {
    await queryClient.invalidateQueries({ queryKey: catalogosNominaQueryKeys.bancos() });
  }, [queryClient]);

  const cargarConfiguracion = useCallback(async () => {
    await queryClient.invalidateQueries({ queryKey: catalogosNominaQueryKeys.configuracion() });
  }, [queryClient]);

  const cargarParametrosAnuales = useCallback(async (_anio?: number) => {
    await queryClient.invalidateQueries({ queryKey: catalogosNominaQueryKeys.all });
  }, [queryClient]);

  const cargarTodos = useCallback(async () => {
    await queryClient.invalidateQueries({ queryKey: catalogosNominaQueryKeys.all });
  }, [queryClient]);

  const actualizarConfiguracion = async (data: Partial<ConfiguracionNomina>): Promise<boolean> => {
    try {
      await configMutation.mutateAsync(data);
      return true;
    } catch {
      return false;
    }
  };

  // Utilidades de búsqueda
  const obtenerEpsPorId = useCallback(
    (id: number) => eps.find(e => e.id === id),
    [eps]
  );

  const obtenerFondoPensionPorId = useCallback(
    (id: number) => fondosPension.find(f => f.id === id),
    [fondosPension]
  );

  const obtenerFondoCesantiasPorId = useCallback(
    (id: number) => fondosCesantias.find(f => f.id === id),
    [fondosCesantias]
  );

  const obtenerCajaCompensacionPorId = useCallback(
    (id: number) => cajasCompensacion.find(c => c.id === id),
    [cajasCompensacion]
  );

  const obtenerArlPorId = useCallback(
    (id: number) => arl.find(a => a.id === id),
    [arl]
  );

  const obtenerBancoPorId = useCallback(
    (id: number) => bancos.find(b => b.id === id),
    [bancos]
  );

  // Selectores para dropdowns
  const epsOptions = useMemo(() =>
    eps.filter(e => e.activa).map(e => ({ value: e.id, label: e.nombre, codigo_pila: e.codigo_pila })),
    [eps]
  );

  const fondosPensionOptions = useMemo(() =>
    fondosPension.filter(f => f.activo).map(f => ({ value: f.id, label: f.nombre, codigo_pila: f.codigo_pila })),
    [fondosPension]
  );

  const fondosCesantiasOptions = useMemo(() =>
    fondosCesantias.filter(f => f.activo).map(f => ({ value: f.id, label: f.nombre, codigo_pila: f.codigo_pila })),
    [fondosCesantias]
  );

  const cajasCompensacionOptions = useMemo(() =>
    cajasCompensacion.filter(c => c.activa).map(c => ({ value: c.id, label: c.nombre })),
    [cajasCompensacion]
  );

  const arlOptions = useMemo(() =>
    arl.filter(a => a.activa).map(a => ({ value: a.id, label: a.nombre })),
    [arl]
  );

  const bancosOptions = useMemo(() =>
    bancos.filter(b => b.activo).map(b => ({ value: b.id, label: b.nombre, codigo_ach: b.codigo_ach })),
    [bancos]
  );

  return {
    // Estado (con aliases de compatibilidad)
    catalogos,
    loading,
    loadingEps: epsQuery.isLoading,
    loadingPension: pensionQuery.isLoading,
    loadingCesantias: cesantiasQuery.isLoading,
    loadingCajas: cajasQuery.isLoading,
    loadingArl: arlQuery.isLoading,
    loadingBancos: bancosQuery.isLoading,
    loadingConfiguracion: configQuery.isLoading,
    loadingParametros: parametrosQuery.isLoading,
    error: errorMessage,

    // Acciones de carga
    cargarTodos,
    cargarEps,
    cargarFondosPension,
    cargarFondosCesantias,
    cargarCajasCompensacion,
    cargarArl,
    cargarBancos,
    cargarConfiguracion,
    cargarParametrosAnuales,

    // Alias para compatibilidad
    refresh: cargarTodos,

    // Acciones CRUD
    actualizarConfiguracion,

    // Utilidades
    obtenerEpsPorId,
    obtenerFondoPensionPorId,
    obtenerFondoCesantiasPorId,
    obtenerCajaCompensacionPorId,
    obtenerArlPorId,
    obtenerBancoPorId,

    // Selectores
    epsOptions,
    fondosPensionOptions,
    fondosCesantiasOptions,
    cajasCompensacionOptions,
    arlOptions,
    bancosOptions,
  };
};
