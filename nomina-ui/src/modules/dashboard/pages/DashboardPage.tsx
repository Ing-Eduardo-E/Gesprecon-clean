import { useDashboardKpis } from '../hooks/useDashboardKpis'
import { formatCOP } from '@/shared/lib/format'
import { LoadingFallback } from '@/shared/components/LoadingFallback'

type KpiCardProps = {
  label: string
  value: string | number
  subtext?: string
}

function KpiCard({ label, value, subtext }: KpiCardProps) {
  return (
    <div className="rounded-lg border border-neutral-200 bg-white p-5 shadow-sm">
      <p className="text-xs font-medium uppercase tracking-wide text-neutral-500">{label}</p>
      <p className="mt-1 text-2xl font-semibold text-neutral-900">{value}</p>
      {subtext && <p className="mt-0.5 text-xs text-neutral-400">{subtext}</p>}
    </div>
  )
}

export default function DashboardPage() {
  const { data: kpis, isLoading, isError } = useDashboardKpis()

  if (isLoading) return <LoadingFallback text="Cargando indicadores..." />

  if (isError || !kpis) {
    return (
      <div className="rounded-lg border border-red-200 bg-red-50 p-4 text-sm text-red-700">
        No se pudieron cargar los indicadores del dashboard. Intenta nuevamente.
      </div>
    )
  }

  return (
    <div className="flex flex-col gap-6">
      <div>
        <h1 className="text-xl font-semibold text-neutral-900">Dashboard de Nómina</h1>
        <p className="mt-1 text-sm text-neutral-500">Resumen del período actual.</p>
      </div>

      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
        <KpiCard label="Empleados activos" value={kpis.empleados_activos} />
        <KpiCard label="Períodos en proceso" value={kpis.periodos_en_proceso} />
        <KpiCard label="Novedades pendientes" value={kpis.novedades_pendientes} />
        <KpiCard
          label="Total devengado (mes)"
          value={formatCOP(kpis.total_devengado_mes)}
        />
        <KpiCard
          label="Total deducciones (mes)"
          value={formatCOP(kpis.total_deducciones_mes)}
        />
        <KpiCard
          label="Neto a pagar (mes)"
          value={formatCOP(kpis.total_neto_mes)}
        />
      </div>
    </div>
  )
}
