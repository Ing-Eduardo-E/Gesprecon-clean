import React, { memo, useEffect, useRef } from 'react'
import { Loader2, AlertTriangle, RefreshCw } from 'lucide-react'
import {
  MetricCard,
  DocumentCountCard,
  PipelineSection,
  ExecutionChart,
  AlertsPanel,
  IncomePipeline,
} from '../components/dashboard'
import { useDashboardPresupuestal } from '../hooks/useDashboardPresupuestal'
import './PresupuestalDashboardPage.css'

// ── Component ────────────────────────────────────────────────

export function PresupuestalDashboardPage() {
  const {
    isLoading,
    isError,
    refetch,
    vigencia,
    gastosKPIs,
    gastosDocs,
    gastosPipeline,
    alerts,
    ingresosKPIs,
    ingresosDocs,
    incomePipelineSteps,
    incomeSaldos,
    agingItems,
    chartData,
  } = useDashboardPresupuestal()

  // ── Loading State ──
  if (isLoading) {
    return (
      <div className="min-h-screen bg-pres-bg flex items-center justify-center transition-colors">
        <div className="flex flex-col items-center gap-4">
          <Loader2 className="h-8 w-8 animate-spin text-pres-accent-yellow" />
          <span className="pres-code text-pres-text-secondary">CARGANDO DASHBOARD PRESUPUESTAL...</span>
        </div>
      </div>
    )
  }

  // ── Error State ──
  if (isError) {
    return (
      <div className="min-h-screen bg-pres-bg flex items-center justify-center transition-colors">
        <div className="pres-card flex flex-col items-center gap-4 p-8 max-w-md">
          <AlertTriangle className="h-10 w-10 text-pres-accent-orange" />
          <span className="pres-title text-pres-text text-center">ERROR AL CARGAR DATOS</span>
          <span className="pres-description text-pres-text-secondary text-center">
            No se pudieron obtener los datos del dashboard presupuestal. Verifica tu conexión e intenta de nuevo.
          </span>
          <button
            onClick={() => refetch()}
            className="flex items-center gap-2 h-10 px-5 bg-pres-accent-yellow hover:bg-pres-accent-yellow/80 text-[#1A1A1A] font-bold text-[11px] tracking-widest transition-all"
          >
            <RefreshCw className="h-3.5 w-3.5" />
            REINTENTAR
          </button>
        </div>
      </div>
    )
  }

  return (
    <div className="min-h-screen bg-pres-bg transition-colors">
      {/* Header */}
      <div className="px-6 pb-6 pt-8 lg:px-10">
        <span className="pres-code text-pres-accent-blue transition-colors">
          [SYSTEM:PRESUPUESTAL]
        </span>
        <h1 className="pres-value mt-2 text-3xl tracking-wider text-pres-text transition-colors">
          EJECUCIÓN PRESUPUESTAL
        </h1>
        <p className="pres-description mt-2 text-pres-text-secondary transition-colors">
          Monitoreo en tiempo real del ciclo presupuestal CDP → RP → OP → PP
          {vigencia ? ` — Vigencia ${vigencia}` : ''}
        </p>
      </div>

      <div className="flex flex-col gap-8 px-6 pb-10 lg:px-10">
        {/* ── Gastos KPIs ───────────────────────────── */}
        <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-4">
          {gastosKPIs.map((kpi) => (
            <MetricCard key={kpi.code} {...kpi} />
          ))}
        </div>

        {/* ── Gastos Doc Counts ─────────────────────── */}
        <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-4">
          {gastosDocs.map((doc) => (
            <DocumentCountCard key={doc.letter} {...doc} />
          ))}
        </div>

        {/* ── Pipeline Section ──────────────────────── */}
        <PipelineSection
          code="[FLOW:001]"
          title="FLUJO DE EJECUCIÓN PRESUPUESTAL"
          steps={gastosPipeline}
        />

        {/* ── Bottom Row: Chart + Alerts ────────────── */}
        <div className="grid h-[340px] grid-cols-1 gap-4 lg:grid-cols-[1fr_380px]">
          <ExecutionChart data={chartData} />
          <AlertsPanel
            code="[!ALERTAS]"
            title="ATENCIÓN REQUERIDA"
            items={alerts}
          />
        </div>

        {/* ── Gradient Divider ──────────────────────── */}
        <div className="h-[3px] w-full bg-gradient-to-r from-pres-accent-blue via-pres-border to-pres-accent-green transition-colors" />

        {/* ── Income Header ─────────────────────────── */}
        <div className="flex flex-wrap items-center justify-between gap-4">
          <div className="flex flex-col gap-2">
            <span className="pres-code text-pres-accent-green transition-colors">
              [SYSTEM:INGRESOS]
            </span>
            <h2 className="pres-value text-[28px] tracking-wider text-pres-text transition-colors">
              PRESUPUESTO DE INGRESOS
            </h2>
            <p className="pres-description text-xs text-pres-text-secondary transition-colors">
              Monitoreo del ciclo: Proyectado → Reconocido → Recaudado
            </p>
          </div>
          <div className="flex items-center gap-3">
            <button 
              className="h-10 px-5 border-2 border-pres-border-subtle bg-transparent hover:bg-pres-bg-inset text-pres-text-secondary font-bold text-[11px] tracking-widest transition-all"
              aria-label="Exportar datos de ingresos"
            >
              EXPORTAR
            </button>
            <button 
              className="h-10 px-5 bg-pres-accent-green hover:bg-pres-accent-green/80 text-[#1A1A1A] font-bold text-[11px] tracking-widest transition-all"
              aria-label="Registrar nuevo recaudo"
            >
              + NUEVO RECAUDO
            </button>
          </div>
        </div>

        {/* ── Income KPIs ───────────────────────────── */}
        <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-4">
          {ingresosKPIs.map((kpi) => (
            <MetricCard key={kpi.code} {...kpi} />
          ))}
        </div>

        {/* ── Income Doc Counts ─────────────────────── */}
        <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-4">
          {ingresosDocs.map((doc) => (
            <DocumentCountCard key={doc.letter} {...doc} />
          ))}
        </div>

        {/* ── Income Bottom Row: Pipeline + Aging ───── */}
        <div className="grid grid-cols-1 gap-4 lg:grid-cols-[1fr_420px]">
          <IncomePipeline
            code="[FLOW:ING]"
            title="FLUJO DE RECAUDO"
            steps={incomePipelineSteps}
            saldos={incomeSaldos}
          />
          <AgingPanel items={agingItems} />
        </div>
      </div>
    </div>
  )
}

// ── Aging Item ──────────────────────────────────────────────────────────────

interface AgingItemData {
  title: string
  description: string
  borderColor: string
  value: string
  valueColor: string
}

const AgingItem = memo(function AgingItem({
  title, description, borderColor, value, valueColor,
}: AgingItemData) {
  const itemRef  = useRef<HTMLDivElement>(null)
  const valueRef = useRef<HTMLSpanElement>(null)

  useEffect(() => {
    if (itemRef.current)  itemRef.current.style.setProperty('--aging-border-color', borderColor)
    if (valueRef.current) valueRef.current.style.setProperty('--aging-value-color',  valueColor)
  }, [borderColor, valueColor])

  return (
    <div
      ref={itemRef}
      className="pres-inset flex items-center justify-between px-4 py-3.5 border-l-4 aging-item transition-colors"
    >
      <div className="flex flex-col gap-1">
        <span className="pres-subtitle text-[11px] text-pres-text transition-colors">{title}</span>
        <span className="pres-code text-[9px] transition-colors">{description}</span>
      </div>
      <span ref={valueRef} className="text-sm font-bold font-mono tracking-wide aging-value transition-colors">
        {value}
      </span>
    </div>
  )
})

// ── Aging Panel ──────────────────────────────────────────────────────────────

const AgingPanel = memo(function AgingPanel({ items }: { items: AgingItemData[] }) {
  return (
    <div className="pres-panel">

      {/* Header — igual que pres-panel-header del resto del dashboard */}
      <div className="pres-panel-header">
        <div className="flex items-center gap-4">
          <span className="pres-code text-pres-accent-blue transition-colors">[CARTERA:001]</span>
          <span className="pres-title transition-colors">AGING DE CARTERA</span>
        </div>
      </div>

      {/* Cuerpo */}
      <div className="flex flex-col gap-2 p-4">
        {items.map((item) => (
          <AgingItem key={item.title} {...item} />
        ))}
      </div>

    </div>
  )
})
