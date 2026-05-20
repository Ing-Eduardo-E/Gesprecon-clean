/**
 * Hooks TanStack Query para los endpoints del Dashboard Presupuestal mejorado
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

const STALE_TIME = 2 * 60 * 1000 // 2 minutos
const REFETCH_INTERVAL = 5 * 60 * 1000 // 5 minutos

export const dashboardQueryKeys = {
  all: ['dashboard-presupuestal-v2'] as const,
  resumen: (vig?: number) => [...dashboardQueryKeys.all, 'resumen', vig] as const,
  tipoGasto: (vig?: number) => [...dashboardQueryKeys.all, 'tipo-gasto', vig] as const,
  topRubros: (vig?: number, limit?: number) => [...dashboardQueryKeys.all, 'top-rubros', vig, limit] as const,
  alertas: (vig?: number) => [...dashboardQueryKeys.all, 'alertas', vig] as const,
  mensual: (vig?: number) => [...dashboardQueryKeys.all, 'mensual', vig] as const,
}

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
    queryKey: dashboardQueryKeys.tipoGasto(vigenciaActual ?? undefined),
    queryFn: () => dashboardService.obtenerEjecucionPorTipo(vigenciaActual ?? undefined),
    staleTime: STALE_TIME,
    refetchOnWindowFocus: false,
    enabled: !!vigenciaActual,
  })
}

export function useTopRubros(limit = 10) {
  const { vigenciaActual } = useVigenciaActual()
  return useQuery<TopRubrosResponse>({
    queryKey: dashboardQueryKeys.topRubros(vigenciaActual ?? undefined, limit),
    queryFn: () => dashboardService.obtenerTopRubros(vigenciaActual ?? undefined, limit),
    staleTime: STALE_TIME,
    refetchOnWindowFocus: false,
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
    refetchOnWindowFocus: true,
    enabled: !!vigenciaActual,
  })
}

export function useEjecucionMensual() {
  const { vigenciaActual } = useVigenciaActual()
  return useQuery<EjecucionMensualData[]>({
    queryKey: dashboardQueryKeys.mensual(vigenciaActual ?? undefined),
    queryFn: () => dashboardService.obtenerEjecucionMensual(vigenciaActual ?? undefined),
    staleTime: STALE_TIME,
    refetchOnWindowFocus: false,
    enabled: !!vigenciaActual,
  })
}
