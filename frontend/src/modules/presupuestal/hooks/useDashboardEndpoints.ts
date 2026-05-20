/**
 * Hooks TanStack Query para los endpoints individuales del Dashboard Presupuestal
 * Usa dashboard.service.ts (endpoints directos) en lugar del servicio agregador
 */

import { useQuery } from '@tanstack/react-query'
import { useVigenciaActual } from './useVigenciaActual'
import {
  dashboardService,
  type ResumenPresupuestalResponse,
  type EjecucionPorTipoResponse,
  type TopRubrosResponse,
  type AlertasResponse,
  type EjecucionMensualData,
} from '../services/dashboard.service'

// ── Query Keys ──────────────────────────────────────────────

export const dashboardQueryKeys = {
  all: ['dashboard-presupuestal-v2'] as const,
  resumen: (vigencia?: number) => [...dashboardQueryKeys.all, 'resumen', vigencia] as const,
  ejecucionTipo: (vigencia?: number) => [...dashboardQueryKeys.all, 'ejecucion-tipo', vigencia] as const,
  topRubros: (vigencia?: number, limit?: number) => [...dashboardQueryKeys.all, 'top-rubros', vigencia, limit] as const,
  alertas: (vigencia?: number) => [...dashboardQueryKeys.all, 'alertas', vigencia] as const,
  ejecucionMensual: (vigencia?: number) => [...dashboardQueryKeys.all, 'ejecucion-mensual', vigencia] as const,
}

const STALE_TIME = 2 * 60 * 1000
const REFETCH_INTERVAL = 5 * 60 * 1000

// ── Hooks ───────────────────────────────────────────────────

export function useResumenPresupuestal() {
  const { vigenciaActual } = useVigenciaActual()
  return useQuery<ResumenPresupuestalResponse>({
    queryKey: dashboardQueryKeys.resumen(vigenciaActual ?? undefined),
    queryFn: () => dashboardService.obtenerResumen(vigenciaActual ?? undefined),
    staleTime: STALE_TIME,
    refetchInterval: REFETCH_INTERVAL,
    refetchOnWindowFocus: true,
    enabled: !!vigenciaActual,
  })
}

export function useEjecucionPorTipo() {
  const { vigenciaActual } = useVigenciaActual()
  return useQuery<EjecucionPorTipoResponse>({
    queryKey: dashboardQueryKeys.ejecucionTipo(vigenciaActual ?? undefined),
    queryFn: () => dashboardService.obtenerEjecucionPorTipo(vigenciaActual ?? undefined),
    staleTime: STALE_TIME,
    refetchInterval: REFETCH_INTERVAL,
    enabled: !!vigenciaActual,
  })
}

export function useTopRubros(limit = 10) {
  const { vigenciaActual } = useVigenciaActual()
  return useQuery<TopRubrosResponse>({
    queryKey: dashboardQueryKeys.topRubros(vigenciaActual ?? undefined, limit),
    queryFn: () => dashboardService.obtenerTopRubros(vigenciaActual ?? undefined, limit),
    staleTime: STALE_TIME,
    refetchInterval: REFETCH_INTERVAL,
    enabled: !!vigenciaActual,
  })
}

export function useAlertasPresupuestales() {
  const { vigenciaActual } = useVigenciaActual()
  return useQuery<AlertasResponse>({
    queryKey: dashboardQueryKeys.alertas(vigenciaActual ?? undefined),
    queryFn: () => dashboardService.obtenerAlertas(vigenciaActual ?? undefined),
    staleTime: STALE_TIME,
    refetchInterval: REFETCH_INTERVAL,
    enabled: !!vigenciaActual,
  })
}

export function useEjecucionMensual() {
  const { vigenciaActual } = useVigenciaActual()
  return useQuery<EjecucionMensualData[]>({
    queryKey: dashboardQueryKeys.ejecucionMensual(vigenciaActual ?? undefined),
    queryFn: () => dashboardService.obtenerEjecucionMensual(vigenciaActual ?? undefined),
    staleTime: STALE_TIME,
    refetchInterval: REFETCH_INTERVAL,
    enabled: !!vigenciaActual,
  })
}
