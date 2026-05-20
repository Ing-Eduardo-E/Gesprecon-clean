/**
 * CentrosCostosDashboard — Panel de resumen de centros de costos
 * Sistema GESPRECON — Módulo Configuración (Esmeralda/Teal)
 */

import React from 'react'
import { useNavigate } from 'react-router-dom'
import {
  ArrowLeft,
  Settings2,
  Percent,
  Building2,
  Droplets,
  Trash2,
  Wind,
  CheckCircle2,
  AlertTriangle,
  ChevronRight,
  LayoutGrid,
  PieChart,
  ShieldCheck,
} from 'lucide-react'
import { useAuth } from '@/modules/autenticacion/hooks/useAuth'
import { useVigenciaContext } from '@/contexts/VigenciaContextDefinition'
import {
  useServiciosPublicos,
  useDistribucionVigencia,
} from '@/modules/configuracion/hooks/useCentrosCostos'
import type { CodigoCentroCosto } from '@/modules/configuracion/types/centrosCostos.types'
import {
  NOMBRE_CENTRO,
  BADGE_COLOR_CENTRO,
} from '@/modules/configuracion/types/centrosCostos.types'
import { cn } from '@/lib/utils'
import './CentrosCostosDashboard.css'

// ── Icono y colores por código de centro ─────────────────────
const ICON_CENTRO: Record<CodigoCentroCosto, React.ComponentType<{ className?: string }>> = {
  ADM: Building2,
  ACU: Droplets,
  ALC: Trash2,
  ASE: Wind,
}

const BAR_COLOR: Record<CodigoCentroCosto, string> = {
  ADM: 'bg-slate-500',
  ACU: 'bg-blue-500',
  ALC: 'bg-emerald-500',
  ASE: 'bg-orange-500',
}

const ICON_BG: Record<CodigoCentroCosto, string> = {
  ADM: 'bg-slate-100 dark:bg-slate-800 text-slate-600 dark:text-slate-300',
  ACU: 'bg-blue-50 dark:bg-blue-950/50 text-blue-600 dark:text-blue-400',
  ALC: 'bg-emerald-50 dark:bg-emerald-950/50 text-emerald-600 dark:text-emerald-400',
  ASE: 'bg-orange-50 dark:bg-orange-950/50 text-orange-600 dark:text-orange-400',
}

// ── Skeleton ─────────────────────────────────────────────────
const Skeleton: React.FC<{ className?: string }> = ({ className }) => (
  <div className={cn('animate-pulse rounded bg-slate-200 dark:bg-slate-700', className)} />
)

// ── KPI Card ─────────────────────────────────────────────────
interface KpiCardProps {
  label: string
  value: React.ReactNode
  sub: string
  icon: React.ComponentType<{ className?: string }>
  accent: string
  loading?: boolean
}

const KpiCard: React.FC<KpiCardProps> = ({ label, value, sub, icon: Icon, accent, loading }) => (
  <div className="rounded-xl border border-border bg-card p-5 shadow-sm flex flex-col gap-3">
    <div className="flex items-center justify-between">
      <p className="text-xs font-semibold uppercase tracking-widest text-muted-foreground">{label}</p>
      <div className={cn('h-8 w-8 rounded-lg flex items-center justify-center', accent)}>
        <Icon className="h-4 w-4" />
      </div>
    </div>
    {loading ? (
      <Skeleton className="h-8 w-20" />
    ) : (
      <p className="text-3xl font-bold tracking-tight text-foreground">{value}</p>
    )}
    <p className="text-xs text-muted-foreground">{sub}</p>
  </div>
)

// ── Fila de distribución ─────────────────────────────────────
interface DistRowProps {
  codigo: CodigoCentroCosto
  nombre: string
  porcentaje: number
  activo: boolean
}

const DistRow: React.FC<DistRowProps> = ({ codigo, nombre, porcentaje, activo }) => {
  const Icon = ICON_CENTRO[codigo] ?? Building2
  const barColor = BAR_COLOR[codigo] ?? 'bg-emerald-500'
  const iconBg = ICON_BG[codigo] ?? ''
  const badge = BADGE_COLOR_CENTRO[codigo] ?? ''
  const barRef = React.useRef<HTMLDivElement>(null)
  React.useEffect(() => {
    if (barRef.current) barRef.current.style.width = `${Math.min(porcentaje, 100)}%`
  }, [porcentaje])

  return (
    <div className={cn(
      'flex items-center gap-4 px-5 py-4 transition-colors',
      activo ? 'hover:bg-accent/40 dark:hover:bg-slate-800/50' : 'opacity-50'
    )}>
      {/* Icono */}
      <div className={cn('h-9 w-9 rounded-lg flex items-center justify-center shrink-0', iconBg)}>
        <Icon className="h-4 w-4" />
      </div>

      {/* Info + barra */}
      <div className="flex-1 min-w-0 space-y-1.5">
        <div className="flex items-center gap-2">
          <span className="text-sm font-semibold text-foreground truncate">
            {NOMBRE_CENTRO[codigo] ?? nombre}
          </span>
          <span className={cn('text-[10px] font-bold px-1.5 py-0.5 rounded font-mono', badge)}>
            {codigo}
          </span>
          {!activo && (
            <span className="text-[10px] text-muted-foreground italic">inactivo</span>
          )}
        </div>
        {activo && (
          <div className="relative h-1.5 w-full overflow-hidden rounded-full bg-slate-100 dark:bg-slate-700">
            <div
              ref={barRef}
              className={cn('absolute inset-y-0 left-0 rounded-full transition-all duration-700 cc-dist-bar', barColor)}
            />
          </div>
        )}
      </div>

      {/* Porcentaje */}
      <span className={cn(
        'text-base font-bold tabular-nums shrink-0 w-14 text-right',
        activo ? 'text-foreground' : 'text-muted-foreground'
      )}>
        {activo ? `${porcentaje.toFixed(1)}%` : '—'}
      </span>
    </div>
  )
}

// ── Dashboard principal ───────────────────────────────────────
export const CentrosCostosDashboard: React.FC = () => {
  const navigate = useNavigate()
  const { user } = useAuth()
  const { vigenciaActual } = useVigenciaContext()

  const tipoEmpresa = (user?.empresa as { tipo?: string } | undefined)?.tipo
  const esEICE = tipoEmpresa === 'EICE'

  const { data: catalogo = [], isLoading: loadingCatalogo } = useServiciosPublicos()
  const { data: distribucion, isLoading: loadingDist } = useDistribucionVigencia(
    vigenciaActual?.id ?? null
  )

  const isLoading = loadingCatalogo || loadingDist
  const distItems = distribucion?.distribucion ?? []
  const totalActivos = distItems.filter((d) => d.activo).length
  const totalPorcentaje = distribucion?.total_porcentaje ?? 0
  const esValido = distribucion?.es_valido ?? false
  const totalCatalogo = catalogo.length

  return (
    <div className="min-h-screen bg-background text-foreground">

      {/* ── Barra superior ──────────────────────────────────── */}
      <div className="sticky top-0 z-10 bg-background/95 backdrop-blur-sm border-b border-border shadow-sm">
        <div className="mx-auto max-w-6xl px-5 sm:px-8 h-14 flex items-center gap-4">
          <button
            onClick={() => navigate('/dashboard')}
            className="flex items-center gap-1.5 text-sm text-muted-foreground hover:text-slate-800 dark:hover:text-slate-100 transition-colors"
          >
            <ArrowLeft className="h-4 w-4" />
            <span className="font-medium">Módulos</span>
          </button>

          <span className="text-slate-300 dark:text-slate-600">/</span>

          <div className="flex items-center gap-2 flex-1">
            <div className="h-6 w-6 rounded-md bg-gradient-to-br from-emerald-500 to-teal-600 flex items-center justify-center shadow-sm">
              <Percent className="h-3.5 w-3.5 text-white" />
            </div>
            <span className="text-sm font-semibold text-foreground">
              Centros de Costos
            </span>
            {vigenciaActual && (
              <span className="ml-1 text-xs px-2 py-0.5 rounded-full bg-emerald-100 dark:bg-emerald-950/60 text-emerald-700 dark:text-emerald-400 font-semibold border border-emerald-200 dark:border-emerald-800">
                {vigenciaActual.anio}
              </span>
            )}
          </div>

          {esEICE && (
            <button
              onClick={() => navigate('/dashboard/configuracion/centros-costos')}
              className="flex items-center gap-2 rounded-lg bg-emerald-600 hover:bg-emerald-700 active:scale-95 text-white text-xs font-bold px-3 py-2 transition-all shadow-md shadow-emerald-600/20"
            >
              <Settings2 className="h-3.5 w-3.5" />
              Configurar distribución
            </button>
          )}
        </div>
      </div>

      {/* ── Contenido ───────────────────────────────────────── */}
      <main className="mx-auto max-w-6xl px-5 sm:px-8 py-8 space-y-8">

        {/* Encabezado de página */}
        <div className="flex flex-col sm:flex-row sm:items-end justify-between gap-4">
          <div>
            <h1 className="text-2xl font-bold tracking-tight text-foreground">
              Centros de Costos
            </h1>
            <p className="mt-1 text-sm text-muted-foreground">
              {esEICE
                ? 'Distribución presupuestal por servicios públicos domiciliarios (EICE)'
                : 'Gestión de centros de costo de la entidad'}
            </p>
          </div>

          {/* Indicador de estado de distribución */}
          {esEICE && !isLoading && vigenciaActual && (
            <div className={cn(
              'flex items-center gap-2 rounded-lg px-3 py-2 text-xs font-semibold border',
              esValido
                ? 'bg-emerald-50 dark:bg-emerald-950/40 border-emerald-200 dark:border-emerald-800 text-emerald-700 dark:text-emerald-400'
                : 'bg-amber-50 dark:bg-amber-950/40 border-amber-200 dark:border-amber-800 text-amber-700 dark:text-amber-400'
            )}>
              {esValido
                ? <><CheckCircle2 className="h-4 w-4" /> Distribución válida</>
                : <><AlertTriangle className="h-4 w-4" /> Distribución incompleta</>}
            </div>
          )}
        </div>

        {/* Centro activo para entidades públicas */}
        {!esEICE && (
          <div className="rounded-2xl border border-border bg-card shadow-sm overflow-hidden">
            {/* Header de la tarjeta */}
            <div className="flex items-center gap-3 px-5 py-4 border-b border-border bg-slate-50 dark:bg-slate-800/30">
              <div className="h-9 w-9 rounded-xl bg-slate-100 dark:bg-slate-800 flex items-center justify-center shrink-0">
                <Building2 className="h-5 w-5 text-slate-600 dark:text-slate-300" />
              </div>
              <div className="flex-1">
                <p className="text-sm font-bold text-foreground">Centro de Costo Activo</p>
                <p className="text-xs text-muted-foreground">Esta entidad opera con un único centro de gestión presupuestal</p>
              </div>
              <span className="flex items-center gap-1.5 text-xs font-semibold text-emerald-600 dark:text-emerald-400 bg-emerald-50 dark:bg-emerald-950/40 border border-emerald-200 dark:border-emerald-800 rounded-full px-2.5 py-1">
                <ShieldCheck className="h-3.5 w-3.5" />
                Activo
              </span>
            </div>
            {/* Cuerpo */}
            <div className="px-5 py-5 flex items-center gap-5">
              <div className="h-14 w-14 rounded-2xl bg-slate-100 dark:bg-slate-800 flex items-center justify-center shrink-0 shadow-inner">
                <Building2 className="h-7 w-7 text-slate-600 dark:text-slate-300" />
              </div>
              <div className="flex-1 min-w-0">
                <div className="flex items-center gap-2 flex-wrap">
                  <h3 className="text-lg font-bold text-foreground">Centro Administrativo</h3>
                  <span className="text-[10px] font-bold px-1.5 py-0.5 rounded font-mono bg-slate-100 dark:bg-slate-800 text-slate-600 dark:text-slate-300">ADM</span>
                </div>
                <p className="text-sm text-muted-foreground mt-0.5">Gestión presupuestal centralizada — recibe el 100% de la apropiación</p>
                {/* Barra 100% */}
                <div className="mt-3 flex items-center gap-3">
                  <div className="flex-1 h-2 rounded-full bg-slate-100 dark:bg-slate-700 overflow-hidden">
                    <div className="h-full w-full bg-slate-500 rounded-full transition-all duration-700" />
                  </div>
                  <span className="text-sm font-bold tabular-nums text-slate-700 dark:text-slate-200">100%</span>
                </div>
              </div>
            </div>
          </div>
        )}

        {/* KPI Cards */}
        <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
          <KpiCard
            label="Centros activos"
            value={esEICE ? totalActivos : '1'}
            sub={`de ${esEICE ? totalCatalogo : 1} en catálogo`}
            icon={LayoutGrid}
            accent="bg-emerald-100 dark:bg-emerald-950/60 text-emerald-600 dark:text-emerald-400"
            loading={isLoading && esEICE}
          />
          <KpiCard
            label="% distribuido"
            value={
              esEICE
                ? <span className={cn(
                  esValido ? 'text-emerald-600 dark:text-emerald-400' :
                    totalPorcentaje > 100 ? 'text-red-600 dark:text-red-400' :
                      'text-amber-600 dark:text-amber-400'
                )}>
                  {totalPorcentaje.toFixed(1)}%
                </span>
                : '100%'
            }
            sub={esValido ? 'Suma = 100% ✓' : 'Debe sumar exactamente 100%'}
            icon={PieChart}
            accent="bg-teal-100 dark:bg-teal-950/60 text-teal-600 dark:text-teal-400"
            loading={isLoading && esEICE}
          />
          <KpiCard
            label="Vigencia fiscal"
            value={vigenciaActual?.anio ?? '—'}
            sub={vigenciaActual ? 'Vigencia activa seleccionada' : 'Sin vigencia activa'}
            icon={Percent}
            accent="bg-slate-100 dark:bg-slate-800 text-slate-600 dark:text-slate-300"
            loading={false}
          />
        </div>

        {/* Distribución + Catálogo — solo EICE */}
        {esEICE && (
          <div className="grid grid-cols-1 lg:grid-cols-5 gap-6">

            {/* Distribución (3/5) */}
            <div className="lg:col-span-3 rounded-2xl border border-border bg-card shadow-sm overflow-hidden">
              <div className="flex items-center justify-between px-5 py-4 border-b border-border">
                <div className="flex items-center gap-2">
                  <div className="h-6 w-6 rounded-md bg-gradient-to-br from-emerald-500 to-teal-600 flex items-center justify-center">
                    <PieChart className="h-3.5 w-3.5 text-white" />
                  </div>
                  <h2 className="text-sm font-bold text-foreground">
                    Distribución por centro
                  </h2>
                </div>
                {!isLoading && vigenciaActual && (
                  <span className="text-xs text-muted-foreground">
                    Vigencia {vigenciaActual.anio}
                  </span>
                )}
              </div>

              <div className="divide-y divide-border">
                {isLoading ? (
                  Array.from({ length: 3 }).map((_, i) => (
                    <div key={i} className="px-5 py-4 flex items-center gap-4">
                      <Skeleton className="h-9 w-9 rounded-lg" />
                      <div className="flex-1 space-y-2">
                        <Skeleton className="h-3.5 w-28" />
                        <Skeleton className="h-1.5 w-full" />
                      </div>
                      <Skeleton className="h-5 w-12" />
                    </div>
                  ))
                ) : distItems.length > 0 ? (
                  distItems.map((item) => (
                    <DistRow
                      key={item.centro_costo_id}
                      codigo={item.codigo}
                      nombre={item.nombre}
                      porcentaje={item.porcentaje}
                      activo={item.activo}
                    />
                  ))
                ) : (
                  <div className="px-5 py-12 flex flex-col items-center gap-3 text-center">
                    <div className="h-12 w-12 rounded-2xl bg-slate-100 dark:bg-slate-800 flex items-center justify-center">
                      <PieChart className="h-6 w-6 text-slate-400" />
                    </div>
                    <div>
                      <p className="text-sm font-semibold text-slate-600 dark:text-slate-400">
                        Sin distribución configurada
                      </p>
                      <p className="text-xs text-muted-foreground mt-1">
                        {vigenciaActual
                          ? 'No hay distribución para esta vigencia'
                          : 'Selecciona una vigencia activa'}
                      </p>
                    </div>
                    {vigenciaActual && (
                      <button
                        onClick={() => navigate('/dashboard/configuracion/centros-costos')}
                        className="mt-1 flex items-center gap-1 text-xs font-semibold text-emerald-600 dark:text-emerald-400 hover:underline"
                      >
                        Ir a Configuración <ChevronRight className="h-3.5 w-3.5" />
                      </button>
                    )}
                  </div>
                )}
              </div>

              {/* Footer con total */}
              {!isLoading && distItems.length > 0 && (
                <div className={cn(
                  'flex items-center justify-between px-5 py-3 border-t text-xs font-bold',
                  esValido
                    ? 'border-emerald-100 dark:border-emerald-900/40 bg-emerald-50 dark:bg-emerald-950/30 text-emerald-700 dark:text-emerald-400'
                    : 'border-amber-100 dark:border-amber-900/40 bg-amber-50 dark:bg-amber-950/30 text-amber-700 dark:text-amber-400'
                )}>
                  <div className="flex items-center gap-1.5">
                    {esValido
                      ? <CheckCircle2 className="h-3.5 w-3.5" />
                      : <AlertTriangle className="h-3.5 w-3.5" />}
                    {esValido ? 'Distribución completa' : 'Distribución incompleta'}
                  </div>
                  <span className="text-sm tabular-nums">{totalPorcentaje.toFixed(1)}% / 100%</span>
                </div>
              )}
            </div>

            {/* Catálogo (2/5) */}
            <div className="lg:col-span-2 rounded-2xl border border-border bg-card shadow-sm overflow-hidden">
              <div className="flex items-center gap-2 px-5 py-4 border-b border-border">
                <div className="h-6 w-6 rounded-md bg-gradient-to-br from-teal-500 to-emerald-500 flex items-center justify-center">
                  <LayoutGrid className="h-3.5 w-3.5 text-white" />
                </div>
                <h2 className="text-sm font-bold text-foreground">
                  Catálogo de servicios
                </h2>
              </div>

              <div className="divide-y divide-border">
                {isLoading ? (
                  Array.from({ length: 3 }).map((_, i) => (
                    <div key={i} className="px-5 py-4 flex items-center gap-3">
                      <Skeleton className="h-8 w-8 rounded-lg" />
                      <div className="space-y-1.5">
                        <Skeleton className="h-3 w-24" />
                        <Skeleton className="h-2.5 w-16" />
                      </div>
                    </div>
                  ))
                ) : catalogo.length > 0 ? (
                  catalogo.map((centro) => {
                    const Icon = ICON_CENTRO[centro.codigo as CodigoCentroCosto] ?? Building2
                    const iconBg = ICON_BG[centro.codigo as CodigoCentroCosto] ?? ''
                    const badge = BADGE_COLOR_CENTRO[centro.codigo as CodigoCentroCosto] ?? ''
                    return (
                      <div key={centro.id} className="flex items-start gap-3 px-5 py-4 hover:bg-slate-50 dark:hover:bg-slate-800/40 transition-colors">
                        <div className={cn('h-8 w-8 rounded-lg flex items-center justify-center shrink-0 mt-0.5', iconBg)}>
                          <Icon className="h-4 w-4" />
                        </div>
                        <div className="min-w-0">
                          <div className="flex items-center gap-1.5 flex-wrap">
                            <span className="text-sm font-semibold text-foreground truncate">
                              {centro.nombre}
                            </span>
                            <span className={cn('text-[10px] font-bold px-1.5 py-0.5 rounded font-mono', badge)}>
                              {centro.codigo}
                            </span>
                          </div>
                          {centro.descripcion && (
                            <p className="text-xs text-muted-foreground mt-0.5 leading-snug">
                              {centro.descripcion}
                            </p>
                          )}
                        </div>
                      </div>
                    )
                  })
                ) : (
                  <div className="px-5 py-10 text-center">
                    <p className="text-xs text-slate-400">Sin centros en catálogo</p>
                  </div>
                )}
              </div>

              {/* CTA a configuración */}
              <div className="px-5 py-4 border-t border-border bg-muted/30 dark:bg-muted/10">
                <button
                  onClick={() => navigate('/dashboard/configuracion/centros-costos')}
                  className="w-full flex items-center justify-center gap-2 text-xs font-bold text-emerald-600 dark:text-emerald-400 hover:text-emerald-700 dark:hover:text-emerald-300 transition-colors py-1"
                >
                  <Settings2 className="h-3.5 w-3.5" />
                  Editar distribución de porcentajes
                </button>
              </div>
            </div>

          </div>
        )}

      </main>
    </div>
  )
}

export default CentrosCostosDashboard

