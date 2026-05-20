/**
 * Hooks para Nómina Electrónica Colombia - DIAN - Migrado a TanStack Query
 * Sistema de Nómina para entidades públicas colombianas
 */

import { useState, useCallback, useMemo } from 'react';
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { nominaElectronicaService } from '../services/nominaElectronicaService';
import type {
  DocumentoNEListItem,
  DocumentoNEDetail,
  DocumentoNEFilters,
  ConfigNominaElectronica,
  ConfigNEUpdateData,
  EstadisticasNE,
  ValidacionConfig,
  ResultadoGeneracion,
  ResultadoEnvio,
  ResumenGeneracion,
  ResumenEnvio,
} from '../types/nominaElectronica.types';

// ==========================================
// Query Key Factory
// ==========================================

export const nominaElectronicaQueryKeys = {
  all: ['nomina', 'electronica'] as const,
  documentos: () => [...nominaElectronicaQueryKeys.all, 'documentos'] as const,
  documentosList: (filtros: DocumentoNEFilters) => [...nominaElectronicaQueryKeys.documentos(), filtros] as const,
  documentoDetail: (id: number) => [...nominaElectronicaQueryKeys.documentos(), 'detail', id] as const,
  config: () => [...nominaElectronicaQueryKeys.all, 'config'] as const,
  validacion: () => [...nominaElectronicaQueryKeys.all, 'validacion'] as const,
  estadisticas: (periodoId: number) => [...nominaElectronicaQueryKeys.all, 'estadisticas', periodoId] as const,
};

// ============================================
// Hook: Lista de Documentos
// ============================================

export const useDocumentosNE = (initialFilters: DocumentoNEFilters = {}) => {
  const queryClient = useQueryClient();
  const [filters, setFilters] = useState<DocumentoNEFilters>(initialFilters);

  const query = useQuery({
    queryKey: nominaElectronicaQueryKeys.documentosList(filters),
    queryFn: () => nominaElectronicaService.listar(filters),
    staleTime: 5 * 60 * 1000,
    refetchOnWindowFocus: false,
    placeholderData: (prev: unknown) => prev,
  });

  const pagination = {
    page: filters.page || 1,
    page_size: filters.page_size || 10,
    total: query.data?.count ?? 0,
    total_pages: Math.ceil((query.data?.count ?? 0) / (filters.page_size || 10)),
    has_next: !!query.data?.next,
    has_prev: !!query.data?.previous,
  };

  const cambiarPagina = (page: number) => {
    setFilters(prev => ({ ...prev, page }));
  };

  const cambiarFiltros = (nuevosFiltros: DocumentoNEFilters) => {
    setFilters({ ...nuevosFiltros, page: 1 });
  };

  const refrescar = () => {
    queryClient.invalidateQueries({ queryKey: nominaElectronicaQueryKeys.documentos() });
  };

  return {
    documentos: query.data?.results ?? [],
    loading: query.isLoading,
    error: query.error ? (query.error instanceof Error ? query.error.message : 'Error al cargar documentos') : null,
    pagination,
    filters,
    cambiarPagina,
    cambiarFiltros,
    refrescar,
  };
};

// ============================================
// Hook: Detalle de Documento
// ============================================

export const useDocumentoNEDetalle = (documentoId: number | null) => {
  const queryClient = useQueryClient();

  const query = useQuery({
    queryKey: nominaElectronicaQueryKeys.documentoDetail(documentoId!),
    queryFn: () => nominaElectronicaService.obtener(documentoId!),
    enabled: !!documentoId,
    staleTime: 5 * 60 * 1000,
    refetchOnWindowFocus: false,
  });

  return {
    documento: query.data ?? null,
    loading: query.isLoading,
    error: query.error ? (query.error instanceof Error ? query.error.message : 'Error al cargar documento') : null,
    refrescar: () => {
      if (documentoId) {
        queryClient.invalidateQueries({ queryKey: nominaElectronicaQueryKeys.documentoDetail(documentoId) });
      }
    },
  };
};

// ============================================
// Hook: Configuración
// ============================================

export const useConfigNE = () => {
  const queryClient = useQueryClient();

  const configQuery = useQuery({
    queryKey: nominaElectronicaQueryKeys.config(),
    queryFn: () => nominaElectronicaService.obtenerConfiguracion(),
    staleTime: 30 * 60 * 1000,
    refetchOnWindowFocus: false,
  });

  const validacionQuery = useQuery({
    queryKey: nominaElectronicaQueryKeys.validacion(),
    queryFn: () => nominaElectronicaService.validarConfiguracion(),
    staleTime: 30 * 60 * 1000,
    refetchOnWindowFocus: false,
  });

  const updateMutation = useMutation({
    mutationFn: (data: ConfigNEUpdateData) => nominaElectronicaService.actualizarConfiguracion(data),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: nominaElectronicaQueryKeys.config() });
      queryClient.invalidateQueries({ queryKey: nominaElectronicaQueryKeys.validacion() });
    },
  });

  const actualizarConfiguracion = async (data: ConfigNEUpdateData) => {
    try {
      const configActualizada = await updateMutation.mutateAsync(data);
      return { success: true, data: configActualizada };
    } catch (err: unknown) {
      const errorMessage = err instanceof Error ? err.message : 'Error al actualizar configuración';
      return { success: false, error: errorMessage };
    }
  };

  return {
    config: configQuery.data ?? null,
    validacion: validacionQuery.data ?? null,
    loading: configQuery.isLoading || validacionQuery.isLoading,
    saving: updateMutation.isPending,
    error: configQuery.error
      ? (configQuery.error instanceof Error ? configQuery.error.message : 'Error al cargar configuración')
      : null,
    cargarConfiguracion: () => {
      queryClient.invalidateQueries({ queryKey: nominaElectronicaQueryKeys.config() });
      queryClient.invalidateQueries({ queryKey: nominaElectronicaQueryKeys.validacion() });
    },
    actualizarConfiguracion,
  };
};

// ============================================
// Hook: Estadísticas
// ============================================

export const useEstadisticasNE = (periodoId: number | null) => {
  const queryClient = useQueryClient();

  const query = useQuery({
    queryKey: nominaElectronicaQueryKeys.estadisticas(periodoId!),
    queryFn: () => nominaElectronicaService.obtenerEstadisticas(periodoId!),
    enabled: !!periodoId,
    staleTime: 5 * 60 * 1000,
    refetchOnWindowFocus: false,
  });

  const estadisticas = query.data ?? null;

  // Helpers para calcular métricas
  const metricas = useMemo(() => {
    if (!estadisticas) return null;

    const { por_estado, total_documentos, pendientes_generar } = estadisticas;
    const totalEnviados = por_estado.aceptado + por_estado.rechazado + por_estado.error;
    const porcentajeAceptados = totalEnviados > 0
      ? Math.round((por_estado.aceptado / totalEnviados) * 100)
      : 0;

    return {
      porcentajeGenerados: total_documentos > 0
        ? Math.round(((total_documentos - pendientes_generar) / total_documentos) * 100)
        : 0,
      porcentajeAceptados,
      pendientesEnvio: por_estado.generado,
      conErrores: por_estado.rechazado + por_estado.error,
    };
  }, [estadisticas]);

  return {
    estadisticas,
    metricas,
    loading: query.isLoading,
    error: query.error ? (query.error instanceof Error ? query.error.message : 'Error al cargar estadísticas') : null,
    refrescar: () => {
      if (periodoId) {
        queryClient.invalidateQueries({ queryKey: nominaElectronicaQueryKeys.estadisticas(periodoId) });
      }
    },
  };
};

// ============================================
// Hook: Operaciones (mutations)
// ============================================

export const useNEOperaciones = () => {
  const queryClient = useQueryClient();
  const [resultado, setResultado] = useState<ResultadoGeneracion | ResultadoEnvio | ResumenGeneracion | ResumenEnvio | null>(null);

  const resetear = () => {
    setResultado(null);
  };

  const generarMutation = useMutation({
    mutationFn: (nominaEmpleadoId: number) => nominaElectronicaService.generar(nominaEmpleadoId),
    onSuccess: (data) => {
      setResultado(data);
      queryClient.invalidateQueries({ queryKey: nominaElectronicaQueryKeys.documentos() });
    },
  });

  const generarPeriodoMutation = useMutation({
    mutationFn: ({ periodoId, empleadosIds }: { periodoId: number; empleadosIds?: number[] }) =>
      nominaElectronicaService.generarPeriodo(periodoId, empleadosIds),
    onSuccess: (data) => {
      setResultado(data);
      queryClient.invalidateQueries({ queryKey: nominaElectronicaQueryKeys.documentos() });
      queryClient.invalidateQueries({ queryKey: nominaElectronicaQueryKeys.all });
    },
  });

  const enviarMutation = useMutation({
    mutationFn: (documentoId: number) => nominaElectronicaService.enviar(documentoId),
    onSuccess: (data) => {
      setResultado(data);
      queryClient.invalidateQueries({ queryKey: nominaElectronicaQueryKeys.documentos() });
    },
  });

  const enviarPendientesMutation = useMutation({
    mutationFn: ({ limite, periodoId }: { limite?: number; periodoId?: number }) =>
      nominaElectronicaService.enviarPendientes(limite, periodoId),
    onSuccess: (data) => {
      setResultado(data);
      queryClient.invalidateQueries({ queryKey: nominaElectronicaQueryKeys.documentos() });
      queryClient.invalidateQueries({ queryKey: nominaElectronicaQueryKeys.all });
    },
  });

  const consultarEstadoMutation = useMutation({
    mutationFn: (documentoId: number) => nominaElectronicaService.consultarEstado(documentoId),
    onSuccess: (data) => {
      setResultado(data);
      queryClient.invalidateQueries({ queryKey: nominaElectronicaQueryKeys.documentos() });
    },
  });

  const generarNotaAjusteMutation = useMutation({
    mutationFn: ({ documentoOriginalId, nominaEmpleadoId, tipoNota }: { documentoOriginalId: number; nominaEmpleadoId: number; tipoNota?: string }) =>
      nominaElectronicaService.generarNotaAjuste(documentoOriginalId, nominaEmpleadoId, tipoNota),
    onSuccess: (data) => {
      setResultado(data);
      queryClient.invalidateQueries({ queryKey: nominaElectronicaQueryKeys.documentos() });
    },
  });

  // Wrapper functions to maintain old API (returning { success, data/error })
  const generarDocumento = async (nominaEmpleadoId: number) => {
    try {
      const result = await generarMutation.mutateAsync(nominaEmpleadoId);
      return { success: result.exitoso, data: result };
    } catch (err: unknown) {
      const errorMessage = err instanceof Error ? err.message : 'Error al generar documento';
      return { success: false, error: errorMessage };
    }
  };

  const generarPeriodo = async (periodoId: number, empleadosIds?: number[]) => {
    try {
      const result = await generarPeriodoMutation.mutateAsync({ periodoId, empleadosIds });
      return { success: true, data: result };
    } catch (err: unknown) {
      const errorMessage = err instanceof Error ? err.message : 'Error al generar documentos';
      return { success: false, error: errorMessage };
    }
  };

  const enviarDocumento = async (documentoId: number) => {
    try {
      const result = await enviarMutation.mutateAsync(documentoId);
      return { success: result.exitoso, data: result };
    } catch (err: unknown) {
      const errorMessage = err instanceof Error ? err.message : 'Error al enviar documento';
      return { success: false, error: errorMessage };
    }
  };

  const enviarPendientes = async (limite?: number, periodoId?: number) => {
    try {
      const result = await enviarPendientesMutation.mutateAsync({ limite, periodoId });
      return { success: true, data: result };
    } catch (err: unknown) {
      const errorMessage = err instanceof Error ? err.message : 'Error al enviar pendientes';
      return { success: false, error: errorMessage };
    }
  };

  const consultarEstado = async (documentoId: number) => {
    try {
      const result = await consultarEstadoMutation.mutateAsync(documentoId);
      return { success: true, data: result };
    } catch (err: unknown) {
      const errorMessage = err instanceof Error ? err.message : 'Error al consultar estado';
      return { success: false, error: errorMessage };
    }
  };

  const generarNotaAjuste = async (documentoOriginalId: number, nominaEmpleadoId: number, tipoNota?: string) => {
    try {
      const result = await generarNotaAjusteMutation.mutateAsync({ documentoOriginalId, nominaEmpleadoId, tipoNota });
      return { success: result.exitoso, data: result };
    } catch (err: unknown) {
      const errorMessage = err instanceof Error ? err.message : 'Error al generar nota de ajuste';
      return { success: false, error: errorMessage };
    }
  };

  const descargarXML = async (documentoId: number, nombreArchivo: string) => {
    try {
      await nominaElectronicaService.descargarYGuardarXML(documentoId, nombreArchivo);
      return { success: true };
    } catch (err: unknown) {
      const errorMessage = err instanceof Error ? err.message : 'Error al descargar XML';
      return { success: false, error: errorMessage };
    }
  };

  const procesando = generarMutation.isPending || generarPeriodoMutation.isPending ||
    enviarMutation.isPending || enviarPendientesMutation.isPending ||
    consultarEstadoMutation.isPending || generarNotaAjusteMutation.isPending;

  const mutationError = generarMutation.error || generarPeriodoMutation.error ||
    enviarMutation.error || enviarPendientesMutation.error ||
    consultarEstadoMutation.error || generarNotaAjusteMutation.error;

  return {
    procesando,
    resultado,
    error: mutationError ? (mutationError instanceof Error ? mutationError.message : 'Error') : null,
    resetear,
    generarDocumento,
    generarPeriodo,
    enviarDocumento,
    enviarPendientes,
    consultarEstado,
    generarNotaAjuste,
    descargarXML,
  };
};

// ============================================
// Hook Combinado: Gestión Completa (facade)
// ============================================

export const useNominaElectronica = (periodoId?: number) => {
  const documentos = useDocumentosNE(periodoId ? { periodo: periodoId } : {});
  const estadisticas = useEstadisticasNE(periodoId || null);
  const config = useConfigNE();
  const operaciones = useNEOperaciones();

  const refrescarTodo = useCallback(() => {
    documentos.refrescar();
    estadisticas.refrescar();
  }, [documentos.refrescar, estadisticas.refrescar]);

  return {
    // Documentos
    documentos: documentos.documentos,
    documentosLoading: documentos.loading,
    documentosError: documentos.error,
    pagination: documentos.pagination,
    filters: documentos.filters,
    cambiarPagina: documentos.cambiarPagina,
    cambiarFiltros: documentos.cambiarFiltros,

    // Estadísticas
    estadisticas: estadisticas.estadisticas,
    metricas: estadisticas.metricas,
    estadisticasLoading: estadisticas.loading,

    // Configuración
    config: config.config,
    validacion: config.validacion,
    configLoading: config.loading,
    configSaving: config.saving,
    actualizarConfig: config.actualizarConfiguracion,

    // Operaciones
    procesando: operaciones.procesando,
    resultado: operaciones.resultado,
    operacionError: operaciones.error,
    generarDocumento: operaciones.generarDocumento,
    generarPeriodo: operaciones.generarPeriodo,
    enviarDocumento: operaciones.enviarDocumento,
    enviarPendientes: operaciones.enviarPendientes,
    consultarEstado: operaciones.consultarEstado,
    generarNotaAjuste: operaciones.generarNotaAjuste,
    descargarXML: operaciones.descargarXML,
    resetearOperacion: operaciones.resetear,

    // Refrescar
    refrescarTodo,
    refrescarDocumentos: documentos.refrescar,
    refrescarEstadisticas: estadisticas.refrescar,
  };
};
