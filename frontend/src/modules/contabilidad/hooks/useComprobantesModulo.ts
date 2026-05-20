/**
 * Hook para obtener datos del dashboard de contabilidad por módulo.
 * Consume /api/contabilidad/dashboard/ y /api/contabilidad/comprobantes/pendientes/
 */

import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import api from '@/services/api'
import { useVigenciaContext } from '@/contexts/VigenciaContextDefinition'
import { comprobantesModuloService, type GenerarComprobanteParams } from '../services/comprobantes-modulo.service'

// ── Tipos ──────────────────────────────────────────────────────────

export interface ResumenModuloPresupuestal {
  causaciones_op: number
  egresos_pp: number
  ingresos_rec: number
  ingresos_rca: number
}

export interface ResumenModuloNomina {
  causaciones: number
  egresos: number
  pila: number
}

export interface DashboardPorModulo {
  presupuestal: ResumenModuloPresupuestal
  nomina: ResumenModuloNomina
  manual: number
}

export interface ActividadReciente {
  id: number
  numero: number
  fecha: string
  concepto: string
  estado: string
  referencia_modulo: string | null
  tipo__codigo: string
  tipo__nombre: string
}

export interface DashboardContabilidadData {
  metricas: Array<{ etiqueta: string; valor: number | string; formato: string }>
  resumen_periodo_actual: {
    periodo: string
    total_debitos: number
    total_creditos: number
    saldo: number
    numero_asientos: number
    asientos_pendientes: number
  }
  por_modulo: DashboardPorModulo
  actividades_recientes: ActividadReciente[]
  alertas: unknown[]
}

export interface PendientesPresupuestal {
  ops_sin_comprobante: number
  pps_sin_comprobante: number
  detalle_ops: Array<{ id: number; numero_op: string; fecha_causacion: string; valor_op: string }>
  detalle_pps: Array<{ id: number; numero_pp: string; fecha_expedicion: string; valor_pago: string }>
}

export interface PendientesNomina {
  periodos_sin_comprobante: number
  detalle: Array<{ id: number; nombre: string; fecha_inicio: string; fecha_fin: string }>
}

export interface PendientesData {
  presupuestal?: PendientesPresupuestal | { error: string }
  nomina?: PendientesNomina | { error: string }
}

// ── Query Keys ─────────────────────────────────────────────────────

export const comprobantesModuloKeys = {
  dashboard: (vigencia?: number) => ['contabilidad', 'dashboard-modulo', vigencia] as const,
  pendientes: (vigencia?: number, modulo?: string) =>
    ['contabilidad', 'pendientes', vigencia, modulo] as const,
}

// ── Hooks ──────────────────────────────────────────────────────────

export function useDashboardContabilidad() {
  const { vigenciaActual } = useVigenciaContext()
  const vigencia = vigenciaActual?.anio

  return useQuery({
    queryKey: comprobantesModuloKeys.dashboard(vigencia),
    queryFn: async (): Promise<DashboardContabilidadData> => {
      const params = vigencia ? { vigencia } : {}
      const res = await api.get('/contabilidad/dashboard/', { params })
      return res.data.data
    },
    staleTime: 2 * 60 * 1000,
    refetchOnWindowFocus: false,
  })
}

export function useComprobantesPendientes(modulo?: string) {
  const { vigenciaActual } = useVigenciaContext()
  const vigencia = vigenciaActual?.anio

  return useQuery({
    queryKey: comprobantesModuloKeys.pendientes(vigencia, modulo),
    queryFn: async (): Promise<PendientesData> => {
      const params: Record<string, unknown> = {}
      if (vigencia) params.vigencia = vigencia
      if (modulo) params.modulo = modulo
      const res = await api.get('/contabilidad/comprobantes/pendientes/', { params })
      return res.data.data
    },
    staleTime: 60 * 1000,
    refetchOnWindowFocus: false,
  })
}

export function useGenerarComprobante() {
  const queryClient = useQueryClient()

  return useMutation({
    mutationFn: (params: GenerarComprobanteParams) =>
      comprobantesModuloService.generarComprobante(params),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['contabilidad'] })
    },
  })
}
