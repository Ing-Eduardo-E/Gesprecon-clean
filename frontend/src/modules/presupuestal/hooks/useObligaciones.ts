/**
 * Hooks personalizados para gestión de Obligaciones Presupuestales
 */
import { useQuery, useMutation, useQueryClient, keepPreviousData } from '@tanstack/react-query';
import axios from 'axios';
import { toast } from 'sonner';
import obligacionesService from '../services/obligacionesService';

function getOPErrorMessage(error: unknown, fallback: string): string {
  if (axios.isAxiosError(error)) {
    return error.response?.data?.detail || error.response?.data?.message || fallback;
  }
  if (error instanceof Error) return error.message;
  return fallback;
}
import type {
  ObligacionPresupuestal,
  ObligacionDetalle,
  CrearOPDesdeRP,
  CrearOPDesdeCronograma,
  FiltrosOP,
  DashboardPagos,
  EstadisticasOP,
  CuotaListaOP,
  PlantillaOP
} from '../services/obligacionesService';

// Exportar tipos para uso en otros componentes
export type { FiltrosOP, CuotaListaOP, PlantillaOP, DashboardPagos, EstadisticasOP };

// Keys para React Query
export const obligacionesKeys = {
  all: ['obligaciones'] as const,
  lists: () => [...obligacionesKeys.all, 'list'] as const,
  list: (filtros: FiltrosOP) => [...obligacionesKeys.lists(), filtros] as const,
  details: () => [...obligacionesKeys.all, 'detail'] as const,
  detail: (id: number) => [...obligacionesKeys.details(), id] as const,
  estadisticas: () => [...obligacionesKeys.all, 'estadisticas'] as const,
  dashboard: (fecha_desde?: string, fecha_hasta?: string) =>
    [...obligacionesKeys.all, 'dashboard', fecha_desde, fecha_hasta] as const,
  cuotasListas: (fecha_limite?: string) =>
    [...obligacionesKeys.all, 'cuotas-listas', fecha_limite] as const,
  plantilla: (cronograma_cuota_id: number) =>
    [...obligacionesKeys.all, 'plantilla', cronograma_cuota_id] as const,
};

/**
 * Hook para listar obligaciones presupuestales
 */
export function useObligaciones(filtros: FiltrosOP = {}) {
  return useQuery({
    queryKey: obligacionesKeys.list(filtros),
    queryFn: () => obligacionesService.listar(filtros),
    staleTime: 5 * 60 * 1000, // 5 minutos
    // Mantener datos anteriores mientras se cargan nuevos (evita parpadeo)
    placeholderData: keepPreviousData,
  });
}

/**
 * Hook para obtener detalle de una obligación
 */
export function useObligacion(id: number, enabled = true) {
  return useQuery({
    queryKey: obligacionesKeys.detail(id),
    queryFn: () => obligacionesService.obtenerDetalle(id),
    enabled: enabled && !!id,
    staleTime: 5 * 60 * 1000,
  });
}

/**
 * Hook para obtener estadísticas de OPs
 */
export function useEstadisticasObligaciones(vigencia?: number) {
  return useQuery({
    queryKey: [...obligacionesKeys.estadisticas(), vigencia],
    queryFn: () => obligacionesService.obtenerEstadisticas(vigencia),
    staleTime: 10 * 60 * 1000, // 10 minutos
  });
}

/**
 * Hook para dashboard de pagos programados
 */
export function useDashboardPagos(fecha_desde?: string, fecha_hasta?: string) {
  return useQuery({
    queryKey: obligacionesKeys.dashboard(fecha_desde, fecha_hasta),
    queryFn: () => obligacionesService.obtenerDashboardPagos(fecha_desde, fecha_hasta),
    staleTime: 5 * 60 * 1000,
  });
}

/**
 * Hook para obtener cuotas listas para OP
 */
export function useCuotasListas(fecha_limite?: string) {
  return useQuery({
    queryKey: obligacionesKeys.cuotasListas(fecha_limite),
    queryFn: () => obligacionesService.obtenerCuotasListas(fecha_limite),
    staleTime: 2 * 60 * 1000, // 2 minutos (más frecuente)
  });
}

/**
 * Hook para obtener plantilla desde cronograma
 */
export function usePlantillaObligacion(cronograma_cuota_id: number, enabled = true) {
  return useQuery({
    queryKey: obligacionesKeys.plantilla(cronograma_cuota_id),
    queryFn: () => obligacionesService.obtenerPlantilla(cronograma_cuota_id),
    enabled: enabled && !!cronograma_cuota_id,
    staleTime: 1 * 60 * 1000, // 1 minuto
  });
}

/**
 * Hook para crear OP desde RP
 */
export function useCrearObligacionDesdeRP() {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: (datos: CrearOPDesdeRP) => obligacionesService.crearDesdeRP(datos),
    onSuccess: (data) => {
      // Invalidar listas y dashboard
      queryClient.invalidateQueries({ queryKey: obligacionesKeys.lists() });
      queryClient.invalidateQueries({ queryKey: obligacionesKeys.estadisticas() });
      queryClient.invalidateQueries({ queryKey: obligacionesKeys.dashboard() });

      toast.success(`OP ${data.numero_op} creada exitosamente`, {
        description: `Valor: $${parseFloat(data.valor_obligacion).toLocaleString()}`
      });
    },
    onError: (error: Error) => {
      toast.error('Error al crear OP', { description: getOPErrorMessage(error, 'Error al crear la obligación presupuestal') });
    },
  });
}

/**
 * Hook para crear OP desde cronograma
 */
export function useCrearObligacionDesdeCronograma() {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: (datos: CrearOPDesdeCronograma) => obligacionesService.crearDesdeCronograma(datos),
    onSuccess: (data) => {
      // Invalidar listas, dashboard y cuotas listas
      queryClient.invalidateQueries({ queryKey: obligacionesKeys.lists() });
      queryClient.invalidateQueries({ queryKey: obligacionesKeys.estadisticas() });
      queryClient.invalidateQueries({ queryKey: obligacionesKeys.dashboard() });
      queryClient.invalidateQueries({ queryKey: obligacionesKeys.cuotasListas() });

      toast.success(`OP ${data.numero_op} generada desde cronograma`, {
        description: `Valor: $${parseFloat(data.valor_obligacion).toLocaleString()}`
      });
    },
    onError: (error: Error) => {
      toast.error('Error al generar OP', { description: getOPErrorMessage(error, 'Error al generar la obligación desde cronograma') });
    },
  });
}

/**
 * Hook para actualizar obligación
 */
export function useActualizarObligacion() {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: ({ id, datos }: { id: number; datos: Partial<ObligacionPresupuestal> }) =>
      obligacionesService.actualizar(id, datos),
    onSuccess: (data) => {
      // Invalidar detalle específico y listas
      queryClient.invalidateQueries({ queryKey: obligacionesKeys.detail(data.id) });
      queryClient.invalidateQueries({ queryKey: obligacionesKeys.lists() });

      toast.success('OP actualizada exitosamente', {
        description: `OP ${data.numero_op}`
      });
    },
    onError: (error: Error) => {
      toast.error('Error al actualizar', { description: getOPErrorMessage(error, 'Error al actualizar la obligación') });
    },
  });
}

/**
 * Hook para causar obligación
 */
export function useCausarObligacion() {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: ({ id, fecha_causacion, observaciones }: {
      id: number;
      fecha_causacion: string;
      observaciones?: string
    }) =>
      obligacionesService.causar(id, fecha_causacion, observaciones),
    onSuccess: (data) => {
      // Invalidar detalle específico, listas y estadísticas
      queryClient.invalidateQueries({ queryKey: obligacionesKeys.detail(data.id) });
      queryClient.invalidateQueries({ queryKey: obligacionesKeys.lists() });
      queryClient.invalidateQueries({ queryKey: obligacionesKeys.estadisticas() });

      toast.success('OP causada exitosamente', {
        description: `OP ${data.numero_op} está ahora CAUSADA`
      });
    },
    onError: (error: Error) => {
      let mensaje = getOPErrorMessage(error, 'Error al causar la obligación');
      if (axios.isAxiosError(error) && error.response?.data?.fecha_causacion?.[0]) {
        mensaje = error.response.data.fecha_causacion[0];
      }
      toast.error('Error al causar OP', { description: mensaje });
    },
  });
}

/**
 * Hook para anular obligación
 */
export function useAnularObligacion() {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: ({ id, motivo }: { id: number; motivo: string }) =>
      obligacionesService.anular(id, motivo),
    onSuccess: (data) => {
      // Invalidar detalle específico, listas, estadísticas y dashboard
      queryClient.invalidateQueries({ queryKey: obligacionesKeys.detail(data.id) });
      queryClient.invalidateQueries({ queryKey: obligacionesKeys.lists() });
      queryClient.invalidateQueries({ queryKey: obligacionesKeys.estadisticas() });
      queryClient.invalidateQueries({ queryKey: obligacionesKeys.dashboard() });
      queryClient.invalidateQueries({ queryKey: obligacionesKeys.cuotasListas() });

      toast.success('OP anulada exitosamente', {
        description: `OP ${data.numero_op} está ahora ANULADA`
      });
    },
    onError: (error: Error) => {
      toast.error('Error al anular OP', { description: getOPErrorMessage(error, 'Error al anular la obligación') });
    },
  });
}

/**
 * Hook para generación masiva de OPs
 */
export function useGenerarObligacionesMasivo() {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: ({ cuotas_ids, datos_comunes }: {
      cuotas_ids: number[];
      datos_comunes?: Record<string, unknown>
    }) => obligacionesService.generarMasivo(cuotas_ids, datos_comunes),
    onSuccess: (data) => {
      // Invalidar todas las queries relacionadas
      queryClient.invalidateQueries({ queryKey: obligacionesKeys.lists() });
      queryClient.invalidateQueries({ queryKey: obligacionesKeys.estadisticas() });
      queryClient.invalidateQueries({ queryKey: obligacionesKeys.dashboard() });
      queryClient.invalidateQueries({ queryKey: obligacionesKeys.cuotasListas() });

      const mensaje = `${data.total_exitosas} de ${data.total_procesadas} OPs generadas`;
      const descripcion = data.total_errores > 0
        ? `${data.total_errores} errores encontrados`
        : 'Todas las OPs generadas exitosamente';

      if (data.total_errores === 0) {
        toast.success('Generación masiva completada', { description: mensaje });
      } else {
        toast.warning('Generación masiva con errores', {
          description: `${mensaje}. ${descripcion}`
        });
      }
    },
    onError: (error: Error) => {
      toast.error('Error generación masiva', { description: getOPErrorMessage(error, 'Error en la generación masiva') });
    },
  });
}

/**
 * Hook para invalidar todas las queries de obligaciones
 */
export function useInvalidarObligaciones() {
  const queryClient = useQueryClient();

  return () => {
    queryClient.invalidateQueries({ queryKey: obligacionesKeys.all });
  };
}