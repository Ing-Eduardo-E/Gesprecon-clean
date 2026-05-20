/**
 * Hook para gestión de vacaciones - Migrado a TanStack Query
 * Sistema de Nómina para entidades públicas colombianas
 */

import { useState } from 'react';
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import type {
  ControlVacaciones,
  SolicitudVacaciones,
  SolicitudVacacionesListItem,
  SolicitudVacacionesCreateData,
  CompensarVacacionesData,
} from '../types';
import { controlVacacionesService, solicitudVacacionesService } from '../services';

// ==========================================
// Query Key Factory
// ==========================================

export const vacacionesQueryKeys = {
  all: ['nomina', 'vacaciones'] as const,
  solicitudes: () => [...vacacionesQueryKeys.all, 'solicitudes'] as const,
  solicitudesList: (estado?: string) => [...vacacionesQueryKeys.solicitudes(), estado] as const,
  solicitudDetail: (id: number) => [...vacacionesQueryKeys.solicitudes(), 'detail', id] as const,
  controlEmpleado: (empleadoId: number) => [...vacacionesQueryKeys.all, 'control', empleadoId] as const,
};

// ==========================================
// Facade Hook (backwards compatibility)
// ==========================================

export const useVacaciones = (estado?: string) => {
  const queryClient = useQueryClient();
  const [solicitudActualId, setSolicitudActualId] = useState<number | null>(null);
  const [controlEmpleadoId, setControlEmpleadoId] = useState<number | null>(null);

  const solicitudesQuery = useQuery({
    queryKey: vacacionesQueryKeys.solicitudesList(estado),
    queryFn: () => solicitudVacacionesService.listar(estado),
    staleTime: 5 * 60 * 1000,
    refetchOnWindowFocus: false,
  });

  const solicitudDetalleQuery = useQuery({
    queryKey: vacacionesQueryKeys.solicitudDetail(solicitudActualId!),
    queryFn: () => solicitudVacacionesService.obtener(solicitudActualId!),
    enabled: !!solicitudActualId,
    staleTime: 5 * 60 * 1000,
    refetchOnWindowFocus: false,
  });

  const controlQuery = useQuery({
    queryKey: vacacionesQueryKeys.controlEmpleado(controlEmpleadoId!),
    queryFn: () => controlVacacionesService.obtenerPorEmpleado(controlEmpleadoId!),
    enabled: !!controlEmpleadoId,
    staleTime: 5 * 60 * 1000,
    refetchOnWindowFocus: false,
  });

  const crearMutation = useMutation({
    mutationFn: (data: SolicitudVacacionesCreateData) => solicitudVacacionesService.crear(data),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: vacacionesQueryKeys.solicitudes() });
    },
  });

  const aprobarMutation = useMutation({
    mutationFn: ({ id, observaciones }: { id: number; observaciones?: string }) =>
      solicitudVacacionesService.aprobar(id, observaciones),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: vacacionesQueryKeys.solicitudes() });
    },
  });

  const rechazarMutation = useMutation({
    mutationFn: ({ id, motivo }: { id: number; motivo: string }) =>
      solicitudVacacionesService.rechazar(id, motivo),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: vacacionesQueryKeys.solicitudes() });
    },
  });

  const compensarMutation = useMutation({
    mutationFn: ({ id, data }: { id: number; data: CompensarVacacionesData }) =>
      solicitudVacacionesService.compensar(id, data),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: vacacionesQueryKeys.solicitudes() });
    },
  });

  const cancelarMutation = useMutation({
    mutationFn: (id: number) => solicitudVacacionesService.eliminar(id),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: vacacionesQueryKeys.solicitudes() });
    },
  });

  // Wrapper functions to maintain old API
  const cargarSolicitudes = () => {
    queryClient.invalidateQueries({ queryKey: vacacionesQueryKeys.solicitudes() });
  };

  const cargarSolicitud = async (id: number) => {
    setSolicitudActualId(id);
    try {
      return await queryClient.fetchQuery({
        queryKey: vacacionesQueryKeys.solicitudDetail(id),
        queryFn: () => solicitudVacacionesService.obtener(id),
      });
    } catch {
      return null;
    }
  };

  const cargarControlEmpleado = async (empleadoId: number) => {
    setControlEmpleadoId(empleadoId);
    try {
      return await queryClient.fetchQuery({
        queryKey: vacacionesQueryKeys.controlEmpleado(empleadoId),
        queryFn: () => controlVacacionesService.obtenerPorEmpleado(empleadoId),
      });
    } catch {
      return null;
    }
  };

  const crearSolicitud = async (data: SolicitudVacacionesCreateData) => {
    try {
      const solicitud = await crearMutation.mutateAsync(data);
      return { success: true, data: solicitud };
    } catch (err: unknown) {
      const errorMessage = err instanceof Error ? err.message : 'Error al crear la solicitud';
      return { success: false, error: errorMessage };
    }
  };

  const aprobarSolicitud = async (id: number, observaciones?: string) => {
    try {
      const result = await aprobarMutation.mutateAsync({ id, observaciones });
      return { success: true, data: result };
    } catch (err: unknown) {
      const errorMessage = err instanceof Error ? err.message : 'Error al aprobar la solicitud';
      return { success: false, error: errorMessage };
    }
  };

  const rechazarSolicitud = async (id: number, motivo: string) => {
    try {
      const result = await rechazarMutation.mutateAsync({ id, motivo });
      return { success: true, data: result };
    } catch (err: unknown) {
      const errorMessage = err instanceof Error ? err.message : 'Error al rechazar la solicitud';
      return { success: false, error: errorMessage };
    }
  };

  const compensarVacaciones = async (id: number, data: CompensarVacacionesData) => {
    try {
      const result = await compensarMutation.mutateAsync({ id, data });
      return { success: true, data: result };
    } catch (err: unknown) {
      const errorMessage = err instanceof Error ? err.message : 'Error al compensar vacaciones';
      return { success: false, error: errorMessage };
    }
  };

  const cancelarSolicitud = async (id: number) => {
    try {
      await cancelarMutation.mutateAsync(id);
      return { success: true };
    } catch (err: unknown) {
      const errorMessage = err instanceof Error ? err.message : 'Error al cancelar la solicitud';
      return { success: false, error: errorMessage };
    }
  };

  const isMutating = crearMutation.isPending || aprobarMutation.isPending ||
    rechazarMutation.isPending || compensarMutation.isPending || cancelarMutation.isPending;

  return {
    // Estado
    solicitudes: solicitudesQuery.data?.results ?? [],
    solicitudActual: solicitudDetalleQuery.data ?? null,
    controlEmpleado: controlQuery.data ?? null,
    loading: solicitudesQuery.isLoading || isMutating,
    error: solicitudesQuery.error
      ? (solicitudesQuery.error instanceof Error ? solicitudesQuery.error.message : 'Error al cargar las solicitudes')
      : null,
    // Acciones
    cargarSolicitudes,
    cargarSolicitud,
    cargarControlEmpleado,
    crearSolicitud,
    aprobarSolicitud,
    rechazarSolicitud,
    compensarVacaciones,
    cancelarSolicitud,
  };
};
