import { useQuery } from '@tanstack/react-query'
import { api } from '@/shared/api/axios'
import type { ProblemDetails } from '@/types'

type MetricasDian = {
  envios_pendientes: number
  envios_rechazados: number
  documentos_pendientes: number
  notas_pendientes: number
  total_aceptados_hoy: number
}

function useDashboardMetricas() {
  return useQuery<MetricasDian, ProblemDetails>({
    queryKey: ['dian', 'metricas'],
    queryFn: async () => {
      const { data } = await api.get<MetricasDian>('/v1/dian/metricas')
      return data
    },
    refetchInterval: 30_000,
  })
}

type MetricCardProps = {
  label: string
  value: number | undefined
  variant?: 'default' | 'warning' | 'danger'
}

function MetricCard({ label, value, variant = 'default' }: MetricCardProps) {
  const color =
    variant === 'danger'
      ? 'text-red-600'
      : variant === 'warning'
        ? 'text-amber-600'
        : 'text-primary-700'

  return (
    <div className="rounded-lg border border-neutral-200 bg-white p-4">
      <p className="text-xs font-medium uppercase tracking-wider text-neutral-500">{label}</p>
      <p className={`mt-1 text-3xl font-bold ${color}`}>{value ?? '—'}</p>
    </div>
  )
}

export default function DashboardPage() {
  const { data, isLoading, isError } = useDashboardMetricas()

  return (
    <div className="space-y-6">
      <div>
        <h2 className="text-xl font-semibold text-neutral-900">Dashboard DIAN</h2>
        <p className="mt-1 text-sm text-neutral-500">
          Resumen de estado de integración con la DIAN
        </p>
      </div>

      {isError && (
        <div className="rounded-md border border-red-200 bg-red-50 p-4 text-sm text-red-700">
          No se pudieron cargar las métricas. Intenta recargar la página.
        </div>
      )}

      {isLoading ? (
        <div className="grid grid-cols-2 gap-4 md:grid-cols-4">
          {Array.from({ length: 5 }).map((_, i) => (
            <div key={i} className="h-24 animate-pulse rounded-lg bg-neutral-100" />
          ))}
        </div>
      ) : (
        <div className="grid grid-cols-2 gap-4 md:grid-cols-4 xl:grid-cols-5">
          <MetricCard label="Envíos pendientes"    value={data?.envios_pendientes}     variant="warning" />
          <MetricCard label="Envíos rechazados"    value={data?.envios_rechazados}     variant="danger" />
          <MetricCard label="Doc. soporte pend."   value={data?.documentos_pendientes} variant="warning" />
          <MetricCard label="Notas pendientes"     value={data?.notas_pendientes}      variant="warning" />
          <MetricCard label="Aceptados hoy"        value={data?.total_aceptados_hoy} />
        </div>
      )}

      <p className="text-xs text-neutral-400">Se actualiza automáticamente cada 30 segundos.</p>
    </div>
  )
}
