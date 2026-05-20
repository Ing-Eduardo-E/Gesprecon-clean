/**
 * Servicio agregador para el Dashboard Presupuestal
 * Orquesta llamadas a múltiples endpoints para poblar el dashboard con datos reales
 */

import { rubrosService } from '../presupuesto/services/rubrosService'
import { DisponibilidadService } from '../disponibilidades/services/disponibilidadService'
import type { DashboardDisponibilidades } from '../disponibilidades/services/disponibilidadService'
import rpService from '../registros/services/rpService'
import type { EstadisticasRP } from '../registros/types/rp.types'
import { obligacionesService } from './obligacionesService'
import type { EstadisticasOP, DashboardPagos } from './obligacionesService'
import { ppService } from '../pagos/services/pp.service'
import type { EstadisticasPP } from '../pagos/types/pp.types'
import { getCartera } from '../ingresos/services/ingresoReconocidoService'
import type { CarteraResponse } from '../ingresos/types/ingreso-reconocido.types'
import api from '@/services/api'
import { logger } from '@/utils/logger'

// ── Tipos del Dashboard ────────────────────────────────────────

export interface ChartDataPoint {
  month: string
  cdp: number
  rp: number
  op: number
}

export interface ResumenPresupuestal {
  empresa: { id: string; nombre: string; tipo: string }
  ingresos: { total: number; actual: number; ejecutado: number; disponible: number; cantidad: number }
  gastos: { total: number; actual: number; ejecutado: number; disponible: number; cantidad: number }
  balance: { inicial: number; actual: number; disponible: number }
  equilibrio: {
    total_ingresos: number; total_gastos: number; diferencia: number
    estado_equilibrio: 'equilibrado' | 'superavit' | 'deficit'
    porcentaje_diferencia: number
  }
}

export interface DashboardPresupuestalData {
  resumen: ResumenPresupuestal
  cdpDashboard: DashboardDisponibilidades
  rpStats: EstadisticasRP
  opStats: EstadisticasOP
  ppStats: EstadisticasPP
  pagosDashboard: DashboardPagos
  cartera: CarteraResponse | null
  chartData: ChartDataPoint[]
}

// ── Utilidades de formato ────────────────────────────────────

/** Formatea número a moneda colombiana abreviada: $12.543M, $850K, $45.2M */
export function formatCurrency(value: number): string {
  if (value === 0) return '$0'
  const abs = Math.abs(value)
  const sign = value < 0 ? '-' : ''
  if (abs >= 1_000_000_000) {
    return `${sign}$${(abs / 1_000_000_000).toFixed(1).replace(/\.0$/, '')}B`
  }
  if (abs >= 1_000_000) {
    return `${sign}$${(abs / 1_000_000).toFixed(abs >= 10_000_000 ? 0 : 1).replace(/\.0$/, '')}M`
  }
  if (abs >= 1_000) {
    return `${sign}$${(abs / 1_000).toFixed(0)}K`
  }
  return `${sign}$${abs.toFixed(0)}`
}

/** Calcula porcentaje con protección contra divisiones por cero */
export function safePercent(part: number, total: number): number {
  if (!total || total === 0) return 0
  return Math.round((part / total) * 1000) / 10 // 1 decimal
}

// ── Servicio ─────────────────────────────────────────────────

export const dashboardPresupuestalService = {
  /**
   * Obtiene todos los datos necesarios para el dashboard presupuestal.
   * Hace llamadas en paralelo a todos los endpoints disponibles.
   * Si alguna llamada falla, devuelve datos por defecto para ese módulo.
   */
  async obtenerDatosDashboard(vigencia?: number): Promise<DashboardPresupuestalData> {
    if (!vigencia) {
      logger.warn('[Dashboard] Se llamó sin vigencia — los datos pueden ser incorrectos')
    }
    const vig = vigencia || 0

    // Ejecutar todas las llamadas en paralelo con manejo individual de errores
    const [
      resumenResult,
      cdpDashResult,
      rpStatsResult,
      opStatsResult,
      ppStatsResult,
      pagosDashResult,
      carteraResult,
      chartResult,
    ] = await Promise.allSettled([
      rubrosService.obtenerResumenPresupuestal(vig),
      DisponibilidadService.obtenerDashboard(vig || undefined),
      rpService.obtenerEstadisticas(vig),
      obligacionesService.obtenerEstadisticas(vig),
      ppService.obtenerEstadisticas(vig),
      obligacionesService.obtenerDashboardPagos(),
      getCartera({ vigencia: vig }).catch(() => null),
      api.get<ChartDataPoint[]>(`/presupuestal/dashboard/ejecucion-mensual/?vigencia=${vig}`)
        .then(r => r.data)
        .catch(() => [] as ChartDataPoint[]),
    ])

    return {
      resumen: resumenResult.status === 'fulfilled'
        ? resumenResult.value
        : defaultResumen(),
      cdpDashboard: cdpDashResult.status === 'fulfilled'
        ? cdpDashResult.value
        : defaultCdpDashboard(),
      rpStats: rpStatsResult.status === 'fulfilled'
        ? rpStatsResult.value
        : defaultRpStats(),
      opStats: opStatsResult.status === 'fulfilled'
        ? opStatsResult.value
        : defaultOpStats(),
      ppStats: ppStatsResult.status === 'fulfilled'
        ? ppStatsResult.value
        : defaultPpStats(),
      pagosDashboard: pagosDashResult.status === 'fulfilled'
        ? pagosDashResult.value
        : defaultPagosDashboard(),
      cartera: carteraResult.status === 'fulfilled'
        ? carteraResult.value
        : null,
      chartData: chartResult.status === 'fulfilled'
        ? chartResult.value
        : [],
    }
  },
}

// ── Valores por defecto (fallback si la API falla) ───────────

function defaultResumen(): ResumenPresupuestal {
  return {
    empresa: { id: '', nombre: '', tipo: '' },
    ingresos: { total: 0, actual: 0, ejecutado: 0, disponible: 0, cantidad: 0 },
    gastos: { total: 0, actual: 0, ejecutado: 0, disponible: 0, cantidad: 0 },
    balance: { inicial: 0, actual: 0, disponible: 0 },
    equilibrio: { total_ingresos: 0, total_gastos: 0, diferencia: 0, estado_equilibrio: 'equilibrado', porcentaje_diferencia: 0 },
  }
}

function defaultCdpDashboard(): DashboardDisponibilidades {
  return {
    resumen: { presupuesto_total: 0, ejecutado_total: 0, porcentaje_ejecucion: 0, cdps_vigentes: 0, valor_cdps_vigentes: 0, total_cdps_año: 0 },
    alertas: { cdps_por_vencer: [] },
    empresa: '', vigencia_fiscal: 0, fecha_consulta: '',
  }
}

function defaultRpStats(): EstadisticasRP {
  return {
    total_rps: 0, total_expedidos: 0, total_anulados: 0,
    valor_total: 0, valor_total_expedido: 0, valor_ejecutado_total: 0,
    total_por_estado: {},
  }
}

function defaultOpStats(): EstadisticasOP {
  return {
    total_ops: 0,
    por_estado: { elaboradas: 0, causadas: 0, anuladas: 0 },
    valores: { total: 0, elaboradas: 0, causadas: 0, anuladas: 0 },
    por_vigencia: {},
  }
}

function defaultPpStats(): EstadisticasPP {
  return {
    empresa_id: 0, vigencia: 0,
    total_elaborados: 0, total_pagados: 0, total_anulados: 0, total_general: 0,
    valor_elaborados: 0, valor_pagados: 0, valor_anulados: 0, valor_total: 0,
    pps_pendientes: 0,
  }
}

function defaultPagosDashboard(): DashboardPagos {
  return {
    metricas: {
      total_cuotas: 0, cuotas_pendientes: 0, cuotas_con_op: 0, cuotas_vencidas: 0,
      valor_total: '0', valor_pendiente: '0', valor_con_op: '0', valor_vencido: '0',
    },
    cuotas_por_mes: {},
    cuotas_pendientes: [],
    cuotas_vencidas: [],
    fecha_desde: '', fecha_hasta: '',
  }
}
