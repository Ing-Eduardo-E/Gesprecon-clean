/**
 * Hook para obtener datos del Dashboard Presupuestal
 * Usa React Query para caché, loading y error handling
 */

import { useQuery } from '@tanstack/react-query'
import { useVigenciaActual } from './useVigenciaActual'
import {
  dashboardPresupuestalService,
  formatCurrency,
  safePercent,
  type DashboardPresupuestalData,
} from '../services/dashboardPresupuestalService'

// ── Tipos de datos transformados para las cards del dashboard ──

export interface MetricKPI {
  code: string
  title: string
  value: string
  valueColor?: string
  progress?: { percent: number; label: string; color: string }
  indicator?: { label: string; color: string }
  borderColor?: string
}

export interface DocCount {
  letter: string
  letterBg: string
  count: string | number
  label: string
}

export interface PipelineStep {
  tag: string
  tagColorClass: string
  borderColorClass: string
  value: string
  label: string
}

export interface AlertItem {
  title: string
  description: string
  borderColorClass: string
  badge?: { label: string; bgColorClass: string }
}

export interface SaldoItem {
  label: string
  value: string
  valueColorClass: string
  percent: string
  percentColorClass: string
}

export interface AgingItem {
  title: string
  description: string
  borderColor: string
  value: string
  valueColor: string
}

export interface ChartMonth {
  month: string
  cdp: number
  rp: number
  op: number
}

// ── Hook principal ───────────────────────────────────────────

export function useDashboardPresupuestal() {
  const { vigenciaActual } = useVigenciaActual()

  const query = useQuery({
    queryKey: ['dashboard-presupuestal', vigenciaActual],
    queryFn: () =>
      dashboardPresupuestalService.obtenerDatosDashboard(vigenciaActual ?? undefined),
    staleTime: 2 * 60 * 1000,   // 2 minutos de caché fresca
    refetchInterval: 5 * 60 * 1000, // Re-fetch cada 5 minutos
    refetchOnWindowFocus: true,
  })

  const data = query.data

  return {
    isLoading: query.isLoading,
    isError: query.isError,
    error: query.error,
    refetch: query.refetch,
    vigencia: vigenciaActual,

    // Datos transformados listos para las cards
    gastosKPIs: data ? buildGastosKPIs(data) : [],
    gastosDocs: data ? buildGastosDocs(data) : [],
    gastosPipeline: data ? buildGastosPipeline(data) : [],
    alerts: data ? buildAlerts(data) : [],
    ingresosKPIs: data ? buildIngresosKPIs(data) : [],
    ingresosDocs: data ? buildIngresosDocs(data) : [],
    incomePipelineSteps: data ? buildIncomePipeline(data) : [],
    incomeSaldos: data ? buildIncomeSaldos(data) : [],
    agingItems: data ? buildAgingItems(data) : [],
    chartData: data?.chartData ?? [],
  }
}

// ── Builders: transforman datos crudos de la API en props de componentes ──

function buildGastosKPIs(d: DashboardPresupuestalData): MetricKPI[] {
  const g = d.resumen.gastos
  const pctEjecutado = safePercent(d.rpStats.valor_total_expedido, g.total)
  const pctCDP = safePercent(d.cdpDashboard.resumen.valor_cdps_vigentes, g.total)
  const pctDisponible = safePercent(g.disponible, g.total)

  return [
    {
      code: '[STAT:001]',
      title: 'PRESUPUESTO APROBADO',
      value: formatCurrency(g.total),
      indicator: { label: `VIGENCIA ${d.cdpDashboard.vigencia_fiscal || ''}`, color: '#FFD600' },
    },
    {
      code: '[STAT:002]',
      title: 'EJECUTADO (RPs)',
      value: formatCurrency(d.rpStats.valor_total_expedido),
      progress: { percent: pctEjecutado, label: `${pctEjecutado}% EJECUTADO`, color: '#FFD600' },
      indicator: { label: `${pctEjecutado}% EJECUTADO`, color: '#FFD600' },
    },
    {
      code: '[STAT:003]',
      title: 'CDPs CERTIFICADOS',
      value: formatCurrency(d.cdpDashboard.resumen.valor_cdps_vigentes),
      indicator: { label: `${pctCDP}% RESERVADO`, color: '#FF6B35' },
    },
    {
      code: '[STAT:004]',
      title: 'DISPONIBLE',
      value: formatCurrency(g.disponible),
      valueColor: 'text-pres-accent-yellow',
      borderColor: '#FFD600',
      indicator: { label: `${pctDisponible}% SIN COMPROMETER`, color: '#4ADE80' },
    },
  ]
}

function buildGastosDocs(d: DashboardPresupuestalData): DocCount[] {
  // OPs activas = causadas + pagadas (ambos estados son válidos en el ciclo de vida)
  const opsActivas = (d.opStats.por_estado.causadas || 0) + (d.opStats.por_estado.pagadas ?? 0)
  return [
    { letter: 'C', letterBg: '#FFD600', count: d.cdpDashboard.resumen.cdps_vigentes, label: 'CDPs ACTIVOS' },
    { letter: 'R', letterBg: '#FF6B35', count: d.rpStats.total_expedidos, label: 'RPs EXPEDIDOS' },
    { letter: 'O', letterBg: '#4ADE80', count: opsActivas, label: 'OPs ACTIVAS' },
    { letter: 'P', letterBg: '#A78BFA', count: d.ppStats.pps_pendientes, label: 'PAGOS PENDIENTES' },
  ]
}

function buildGastosPipeline(d: DashboardPresupuestalData): PipelineStep[] {
  // Valor obligado = causadas + pagadas (ambos estados representan obligaciones reconocidas)
  const valorObligado = (d.opStats.valores.causadas || 0) + (d.opStats.valores.pagadas ?? 0)
  return [
    { tag: 'CDP', tagColorClass: 'text-[#FFD600]', borderColorClass: 'border-[#FFD600]', value: formatCurrency(d.cdpDashboard.resumen.valor_cdps_vigentes), label: 'CERTIFICADO' },
    { tag: 'RP',  tagColorClass: 'text-[#FF6B35]', borderColorClass: 'border-[#FF6B35]', value: formatCurrency(d.rpStats.valor_total_expedido),               label: 'COMPROMETIDO' },
    { tag: 'OP',  tagColorClass: 'text-[#4ADE80]', borderColorClass: 'border-[#4ADE80]', value: formatCurrency(valorObligado),                                 label: 'OBLIGADO' },
    { tag: 'PP',  tagColorClass: 'text-[#A78BFA]', borderColorClass: 'border-[#A78BFA]', value: formatCurrency(d.ppStats.valor_pagados),                       label: 'PAGADO' },
  ]
}

function buildAlerts(d: DashboardPresupuestalData): AlertItem[] {
  const alerts: AlertItem[] = []

  // CDPs por vencer
  const cdpsPorVencer = d.cdpDashboard.alertas.cdps_por_vencer.length
  if (cdpsPorVencer > 0) {
    const diasMin = Math.min(...d.cdpDashboard.alertas.cdps_por_vencer.map(c => c.dias_restantes))
    alerts.push({
      title: `${cdpsPorVencer} CDP${cdpsPorVencer > 1 ? 's' : ''} POR VENCER`,
      description: `Vencen en los próximos ${diasMin} días`,
      borderColorClass: 'border-l-[#FF6B35]',
      badge: { label: 'URGENTE', bgColorClass: 'bg-[#FF6B35]' },
    })
  }

  // Pagos pendientes (PPs elaborados sin pagar)
  if (d.ppStats.pps_pendientes > 0) {
    alerts.push({
      title: `${d.ppStats.pps_pendientes} PAGOS PENDIENTES`,
      description: `Pagos elaborados sin confirmar`,
      borderColorClass: 'border-l-[#FFD600]',
      badge: { label: 'PENDIENTE', bgColorClass: 'bg-[#FFD600]' },
    })
  }

  // RPs en borrador
  const rpsBorrador = d.rpStats.total_por_estado?.['BORRADOR'] || d.rpStats.por_estado?.['BORRADOR'] || 0
  if (rpsBorrador > 0) {
    alerts.push({
      title: `${rpsBorrador} RPs EN BORRADOR`,
      description: 'Pendientes de expedición',
      borderColorClass: 'border-l-[#4ADE80]',
      badge: { label: 'INFO', bgColorClass: 'bg-[#4ADE80]' },
    })
  }

  // OPs elaboradas sin causar
  if (d.opStats.por_estado.elaboradas > 0) {
    alerts.push({
      title: `${d.opStats.por_estado.elaboradas} OPs SIN CAUSAR`,
      description: 'Obligaciones pendientes de causación',
      borderColorClass: 'border-l-[#A78BFA]',
    })
  }

  // Cuotas vencidas
  const cuotasVencidas = d.pagosDashboard.metricas.cuotas_vencidas
  if (cuotasVencidas > 0) {
    alerts.push({
      title: `${cuotasVencidas} CUOTAS VENCIDAS`,
      description: 'Cuotas de cronograma vencidas',
      borderColorClass: 'border-l-[#EF4444]',
      badge: { label: 'VENCIDO', bgColorClass: 'bg-[#EF4444]' },
    })
  }

  // Si no hay alertas, mostrar una positiva
  if (alerts.length === 0) {
    alerts.push({
      title: 'SIN ALERTAS PENDIENTES',
      description: 'Todo al día',
      borderColorClass: 'border-l-[#4ADE80]',
      badge: { label: 'OK', bgColorClass: 'bg-[#4ADE80]' },
    })
  }

  return alerts
}

function buildIngresosKPIs(d: DashboardPresupuestalData): MetricKPI[] {
  const i = d.resumen.ingresos
  const pctReconocido = safePercent(i.ejecutado, i.total)

  // Datos de cartera si están disponibles
  const cartera = d.cartera
  const recaudado = cartera ? parseFloat(cartera.indicadores.total_recaudado) || 0 : 0
  const pctRecaudado = cartera
    ? (parseFloat(cartera.indicadores.porcentaje_recaudado) || 0)
    : (i.ejecutado > 0 ? safePercent(recaudado, i.ejecutado) : 0)
  const valorVencido = cartera ? parseFloat(cartera.indicadores.valor_vencido) || 0 : 0
  const cantVencidos = cartera?.indicadores.cantidad_vencidos || 0

  return [
    {
      code: '[ING:001]',
      title: 'TOTAL PROYECTADO',
      value: formatCurrency(i.total),
      indicator: { label: `AFORO VIGENCIA ${d.cdpDashboard.vigencia_fiscal || ''}`, color: '#4ADE80' },
    },
    {
      code: '[ING:002]',
      title: 'RECONOCIDO',
      value: formatCurrency(i.ejecutado),
      progress: { percent: pctReconocido, label: `${pctReconocido}% RECONOCIDO`, color: '#4ADE80' },
      indicator: { label: `${pctReconocido}% RECONOCIDO`, color: '#4ADE80' },
    },
    {
      code: '[ING:003]',
      title: 'RECAUDADO',
      value: recaudado > 0 ? formatCurrency(recaudado) : formatCurrency(0),
      progress: recaudado > 0 ? { percent: pctRecaudado, label: `${pctRecaudado}% DEL RECONOCIDO`, color: '#FFD600' } : undefined,
      indicator: { label: recaudado > 0 ? `${pctRecaudado}% DEL RECONOCIDO` : 'SIN DATOS', color: '#FFD600' },
    },
    {
      code: '[!CARTERA]',
      title: 'CARTERA VENCIDA',
      value: valorVencido > 0 ? formatCurrency(valorVencido) : '$0',
      valueColor: valorVencido > 0 ? 'text-pres-accent-orange' : undefined,
      borderColor: valorVencido > 0 ? '#FF6B35' : undefined,
      indicator: {
        label: cantVencidos > 0 ? `${cantVencidos} RECONOCIMIENTOS VENCIDOS` : 'SIN CARTERA VENCIDA',
        color: cantVencidos > 0 ? '#FF6B35' : '#4ADE80',
      },
    },
  ]
}

function buildIngresosDocs(d: DashboardPresupuestalData): DocCount[] {
  const cartera = d.cartera
  // Total de reconocimientos emitidos en la vigencia
  const totalReconocimientos = cartera?.indicadores.cantidad_total ?? 0
  // Reconocimientos vencidos (no pagados en fecha)
  const reconocimientosVencidos = cartera?.indicadores.cantidad_vencidos ?? 0

  return [
    { letter: 'P', letterBg: '#4ADE80', count: d.resumen.ingresos.cantidad, label: 'RUBROS INGRESOS' },
    { letter: 'R', letterBg: '#38BDF8', count: totalReconocimientos,         label: 'RECONOCIMIENTOS' },
    // El conteo de recaudos individuales no está disponible en la API actual;
    // se muestra el número de reconocimientos no vencidos como aproximación.
    { letter: '$', letterBg: '#FFD600', count: totalReconocimientos - reconocimientosVencidos, label: 'RECAUDADOS' },
    { letter: '!', letterBg: '#FF6B35', count: reconocimientosVencidos, label: 'VENCIDOS' },
  ]
}

function buildIncomePipeline(d: DashboardPresupuestalData): PipelineStep[] {
  const i = d.resumen.ingresos
  const cartera = d.cartera
  const recaudado = cartera ? parseFloat(cartera.indicadores.total_recaudado) || 0 : 0
  const pctReconocido = safePercent(i.ejecutado, i.total)
  const pctRecaudado = i.ejecutado > 0 ? safePercent(recaudado, i.ejecutado) : 0

  return [
    { tag: 'PROYECTADO', tagColorClass: 'text-[#4ADE80]', borderColorClass: 'border-[#4ADE80]', value: formatCurrency(i.total), label: '100% AFORO' },
    { tag: 'RECONOCIDO', tagColorClass: 'text-[#38BDF8]', borderColorClass: 'border-[#38BDF8]', value: formatCurrency(i.ejecutado), label: `${pctReconocido}% CAUSADO` },
    { tag: 'RECAUDADO', tagColorClass: 'text-[#FFD600]', borderColorClass: 'border-[#FFD600]', value: recaudado > 0 ? formatCurrency(recaudado) : '$0', label: `${pctRecaudado}% COBRADO` },
  ]
}

function buildIncomeSaldos(d: DashboardPresupuestalData): SaldoItem[] {
  const i = d.resumen.ingresos
  const cartera = d.cartera
  const recaudado = cartera ? parseFloat(cartera.indicadores.total_recaudado) || 0 : 0

  const porReconocer = i.total - i.ejecutado
  const pctPorReconocer = safePercent(porReconocer, i.total)

  const porRecaudar = i.ejecutado - recaudado
  const pctPorRecaudar = i.ejecutado > 0 ? safePercent(porRecaudar, i.ejecutado) : 0

  return [
    {
      label: 'SALDO POR RECONOCER',
      value: formatCurrency(porReconocer),
      valueColorClass: 'text-[#FF6B35]',
      percent: `${pctPorReconocer}% PENDIENTE`,
      percentColorClass: 'text-[#FF6B35]',
    },
    {
      label: 'SALDO POR RECAUDAR',
      value: porRecaudar > 0 ? formatCurrency(porRecaudar) : '$0',
      valueColorClass: 'text-[#FFD600]',
      percent: `${pctPorRecaudar}% POR COBRAR`,
      percentColorClass: 'text-[#FFD600]',
    },
  ]
}

function buildAgingItems(d: DashboardPresupuestalData): AgingItem[] {
  const aging = d.cartera?.aging

  if (!aging) {
    return [
      { title: '0 - 30 DÍAS', description: 'Vigente / Al día', borderColor: '#4ADE80', value: '$0', valueColor: '#4ADE80' },
      { title: '30 - 60 DÍAS', description: 'Vencimiento temprano', borderColor: '#FFD600', value: '$0', valueColor: '#FFD600' },
      { title: '60 - 90 DÍAS', description: 'Riesgo moderado', borderColor: '#FF6B35', value: '$0', valueColor: '#FF6B35' },
      { title: '+ 90 DÍAS', description: 'Riesgo alto / Incobrables', borderColor: '#EF4444', value: '$0', valueColor: '#EF4444' },
    ]
  }

  return [
    { title: '0 - 30 DÍAS', description: 'Vigente / Al día', borderColor: '#4ADE80', value: formatCurrency(parseFloat(aging.menor_30_dias) || 0), valueColor: '#4ADE80' },
    { title: '30 - 60 DÍAS', description: 'Vencimiento temprano', borderColor: '#FFD600', value: formatCurrency(parseFloat(aging.entre_30_60_dias) || 0), valueColor: '#FFD600' },
    { title: '60 - 90 DÍAS', description: 'Riesgo moderado', borderColor: '#FF6B35', value: formatCurrency(parseFloat(aging.entre_60_90_dias) || 0), valueColor: '#FF6B35' },
    { title: '+ 90 DÍAS', description: 'Riesgo alto / Incobrables', borderColor: '#EF4444', value: formatCurrency(parseFloat(aging.mayor_90_dias) || 0), valueColor: '#EF4444' },
  ]
}
