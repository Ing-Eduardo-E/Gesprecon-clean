/**
 * Hooks TanStack Query para liquidaciones individuales y periodos colectivos de prestaciones sociales.
 * Sistema de Nómina para entidades públicas colombianas
 */

import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import type {
  LiquidacionPrestaciones,
  LiquidacionIndividualCreateData,
  SimulacionPrestacionesResponse,
  PeriodoNomina,
  PeriodoNominaCreateData,
  PaginatedResponse,
} from '../types';
import { liquidacionPrestacionesService } from '../services';
import { periodoNominaService } from '../services/periodoNominaService';

// ============================================================
// Query Key Factory
// ============================================================

export const prestacionesQueryKeys = {
  all: ['nomina', 'prestaciones'] as const,
  historial: (filtros: Record<string, unknown>) =>
    [...prestacionesQueryKeys.all, 'historial', filtros] as const,
  detalle: (id: number) =>
    [...prestacionesQueryKeys.all, 'detalle', id] as const,
  comprobanteEgreso: (id: number) =>
    [...prestacionesQueryKeys.all, 'comprobante-egreso', id] as const,
};

// Tipos que corresponden a prestaciones sociales colectivas (aplican a todos los empleados)
export const TIPOS_PRESTACIONES_COLECTIVAS = new Set([
  'prima_servicios', 'prima_navidad', 'cesantias', 'intereses_cesantias', 'vacaciones',
]);

export const periodosColectivosQueryKeys = {
  all: ['nomina', 'periodos-colectivos'] as const,
  lista: (anio: number) => [...periodosColectivosQueryKeys.all, 'lista', anio] as const,
};

// ============================================================
// Hooks de consulta
// ============================================================

/**
 * Historial de liquidaciones individuales con filtros opcionales.
 */
export function useHistorialLiquidaciones(filtros: {
  empleado_id?: number;
  tipo?: string;
  estado?: string;
} = {}) {
  return useQuery<LiquidacionPrestaciones[]>({
    queryKey: prestacionesQueryKeys.historial(filtros as Record<string, unknown>),
    queryFn: () => liquidacionPrestacionesService.listarConFiltros(filtros),
    staleTime: 5 * 60 * 1000,
    refetchOnWindowFocus: false,
    placeholderData: (prev) => prev,
  });
}

/**
 * Detalle de una liquidación individual.
 */
export function useDetalleLiquidacion(id: number | null) {
  return useQuery<LiquidacionPrestaciones>({
    queryKey: prestacionesQueryKeys.detalle(id!),
    queryFn: () => liquidacionPrestacionesService.obtener(id!),
    enabled: id !== null,
    staleTime: 5 * 60 * 1000,
  });
}

// ============================================================
// Hooks de mutación
// ============================================================

/**
 * Simula una liquidación individual sin persistir.
 * Usar para poblar los valores en el formulario en tiempo real.
 */
export function useSimularLiquidacion() {
  return useMutation<SimulacionPrestacionesResponse, Error, LiquidacionIndividualCreateData>({
    mutationFn: (data) => liquidacionPrestacionesService.simular(data),
  });
}

/**
 * Crea y persiste una liquidación individual.
 * Invalida el historial al completar.
 */
export function useCrearLiquidacion() {
  const queryClient = useQueryClient();
  return useMutation<LiquidacionPrestaciones, Error, LiquidacionIndividualCreateData>({
    mutationFn: (data) => liquidacionPrestacionesService.crearIndividual(data),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: prestacionesQueryKeys.all });
    },
  });
}

/**
 * Elimina una liquidación del historial.
 */
export function useEliminarLiquidacion() {
  const queryClient = useQueryClient();
  return useMutation<void, Error, number>({
    mutationFn: (id) => liquidacionPrestacionesService.eliminar(id),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: prestacionesQueryKeys.all });
    },
  });
}

/**
 * Aprueba una liquidación (BORRADOR → APROBADA).
 */
export function useAprobarLiquidacion() {
  const queryClient = useQueryClient();
  return useMutation<LiquidacionPrestaciones, Error, number>({
    mutationFn: (id) => liquidacionPrestacionesService.aprobar(id),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: prestacionesQueryKeys.all });
    },
  });
}

/**
 * Paga una liquidación (APROBADA → EN_PAGO) + genera CDP/RP/OP.
 * El tesorero después confirma cada prestación con useConfirmarPagoLiquidacion,
 * momento en que se crean los PPs con numeración real.
 */
export function usePagarLiquidacion() {
  const queryClient = useQueryClient();
  return useMutation<LiquidacionPrestaciones, Error, number>({
    mutationFn: (id) => liquidacionPrestacionesService.pagar(id),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: prestacionesQueryKeys.all });
    },
  });
}

/**
 * Consulta el estado de pago de cada prestación (OPDetalleRubro) en una liquidación EN_PAGO.
 */
export function useEstadoPagosLiquidacion(id: number | null) {
  return useQuery({
    queryKey: [...prestacionesQueryKeys.detalle(id!), 'estado-pagos'] as const,
    queryFn: () => liquidacionPrestacionesService.estadoPagos(id!),
    enabled: id !== null,
    staleTime: 30 * 1000,
  });
}

/**
 * Obtiene los datos del Comprobante de Egreso de una liquidación individual.
 * Solo se habilita para liquidaciones EN_PAGO o PAGADA.
 */
export function useComprobanteEgresoLiquidacion(id: number | null, enabled = false) {
  return useQuery({
    queryKey: prestacionesQueryKeys.comprobanteEgreso(id ?? 0),
    queryFn: () => liquidacionPrestacionesService.comprobanteEgreso(id!),
    enabled: enabled && !!id,
    staleTime: 10 * 60 * 1000,
    refetchOnWindowFocus: false,
  });
}

/**
 * Confirma el pago de conceptos seleccionados. Crea los PPs en ese momento
 * con numeración consecutiva real. Cuando todos quedan confirmados, pasa a PAGADA.
 */
export function useConfirmarPagoLiquidacion() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: ({ id, data }: {
      id: number;
      data: {
        detalle_op_ids: number[];
        fecha_pago?: string;
        medio_pago?: string;
        numero_comprobante?: string;
        observaciones?: string;
      };
    }) => liquidacionPrestacionesService.confirmarPago(id, data),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: prestacionesQueryKeys.all });
    },
  });
}

/**
 * Anula una liquidación (BORRADOR/APROBADA/EN_PAGO → ANULADA).
 */
export function useAnularLiquidacion() {
  const queryClient = useQueryClient();
  return useMutation<LiquidacionPrestaciones, Error, number>({
    mutationFn: (id) => liquidacionPrestacionesService.anular(id),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: prestacionesQueryKeys.all });
    },
  });
}

// ============================================================
// Hooks para periodos colectivos de prestaciones sociales
// ============================================================

/**
 * Lista los periodos de nómina de tipo prestación colectiva para un año dado.
 * Filtra por tipo_nomina en los TIPOS_PRESTACIONES_COLECTIVAS.
 */
export function usePeriodosColectivos(anio: number) {
  return useQuery<PaginatedResponse<PeriodoNomina>>({
    queryKey: periodosColectivosQueryKeys.lista(anio),
    queryFn: () => periodoNominaService.listar({ anio, page_size: 50 }).then((res) => {
      // Filtrar solo los tipos de prestaciones colectivas
      return {
        ...res,
        results: res.results.filter((p) => TIPOS_PRESTACIONES_COLECTIVAS.has(p.tipo_periodo)),
      };
    }),
    staleTime: 5 * 60 * 1000,
    refetchOnWindowFocus: false,
    placeholderData: (prev) => prev,
  });
}

/**
 * Crea un nuevo periodo de prestación colectiva.
 * Invalida la lista de periodos colectivos del año correspondiente.
 */
export function useCrearPeriodoColectivo() {
  const queryClient = useQueryClient();
  return useMutation<PeriodoNomina, Error, PeriodoNominaCreateData>({
    mutationFn: (data) => periodoNominaService.crear(data),
    onSuccess: (data) => {
      queryClient.invalidateQueries({
        queryKey: periodosColectivosQueryKeys.lista(data.anio),
      });
    },
  });
}

/**
 * Calcula (o recalcula) un periodo colectivo.
 * Pasa recalcular=true para forzar recálculo de un periodo ya calculado.
 * Invalida la lista de periodos colectivos.
 */
export function useCalcularPeriodoColectivo(anio: number) {
  const queryClient = useQueryClient();
  return useMutation<{ mensaje: string; empleados_calculados: number }, Error, { id: number; recalcular?: boolean }>({
    mutationFn: ({ id, recalcular }) => periodoNominaService.calcular(id, { recalcular }),
    onSuccess: () => {
      queryClient.invalidateQueries({
        queryKey: periodosColectivosQueryKeys.lista(anio),
      });
    },
  });
}

/**
 * Recalcula los valores monetarios de una liquidación individual en estado
 * BORRADOR o APROBADA. Actualiza in-place sin cambiar el estado.
 * Invalida historial de liquidaciones.
 */
export function useRecalcularLiquidacion() {
  const queryClient = useQueryClient();
  return useMutation<LiquidacionPrestaciones, Error, number>({
    mutationFn: (id) => liquidacionPrestacionesService.recalcular(id),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: prestacionesQueryKeys.all });
    },
  });
}

/**
 * Aprueba un periodo colectivo (genera documentos presupuestales + comprobantes por empleado).
 * Invalida la lista de periodos colectivos.
 */
export function useAprobarPeriodoColectivo(anio: number) {
  const queryClient = useQueryClient();
  return useMutation<{ mensaje: string }, Error, number>({
    mutationFn: (id) => periodoNominaService.aprobar(id),
    onSuccess: () => {
      queryClient.invalidateQueries({
        queryKey: periodosColectivosQueryKeys.lista(anio),
      });
    },
  });
}

/**
 * Cierra un periodo colectivo aprobado.
 * Invalida la lista de periodos colectivos.
 */
export function useCerrarPeriodoColectivo(anio: number) {
  const queryClient = useQueryClient();
  return useMutation<{ mensaje: string }, Error, number>({
    mutationFn: (id) => periodoNominaService.cerrar(id),
    onSuccess: () => {
      queryClient.invalidateQueries({
        queryKey: periodosColectivosQueryKeys.lista(anio),
      });
    },
  });
}
