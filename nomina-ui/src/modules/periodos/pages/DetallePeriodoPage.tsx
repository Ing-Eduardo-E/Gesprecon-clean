import { useParams, Link } from 'react-router-dom'
import { usePeriodoDetalle } from '../hooks/usePeriodoDetalle'
import { LoadingFallback } from '@/shared/components/LoadingFallback'
import { formatDate, formatCOP } from '@/shared/lib/format'

const ESTADO_COLORS: Record<string, string> = {
  BORRADOR: 'bg-neutral-100 text-neutral-600',
  EN_CALCULO: 'bg-yellow-100 text-yellow-700',
  CALCULADO: 'bg-blue-100 text-blue-700',
  APROBADO: 'bg-green-100 text-green-700',
  PAGADO: 'bg-emerald-100 text-emerald-700',
  CERRADO: 'bg-neutral-200 text-neutral-500',
  ANULADO: 'bg-red-100 text-red-600',
}

export default function DetallePeriodoPage() {
  const { id } = useParams<{ id: string }>()
  const periodoId = Number(id ?? '0')
  const { data: periodo, isLoading, isError } = usePeriodoDetalle(periodoId)

  if (isLoading) return <LoadingFallback text="Cargando período..." />

  if (isError || !periodo) {
    return (
      <div className="rounded-lg border border-red-200 bg-red-50 p-4 text-sm text-red-700">
        No se encontró el período o hubo un error al cargarlo.{' '}
        <Link to="/liquidacion" className="font-medium underline">
          Volver al listado
        </Link>
      </div>
    )
  }

  return (
    <div className="flex flex-col gap-6">
      <div className="flex items-center gap-3">
        <Link to="/liquidacion" className="text-sm text-neutral-400 hover:text-neutral-600">
          ← Períodos
        </Link>
        <span className="text-neutral-300">/</span>
        <h1 className="text-xl font-semibold text-neutral-900">{periodo.nombre}</h1>
        <span
          className={`rounded-full px-2 py-0.5 text-xs font-medium ${ESTADO_COLORS[periodo.estado] ?? 'bg-neutral-100 text-neutral-600'}`}
        >
          {periodo.estado}
        </span>
      </div>

      <div className="grid gap-4 md:grid-cols-2">
        {/* Información general */}
        <div className="rounded-lg border border-neutral-200 bg-white p-5 shadow-sm">
          <h2 className="mb-4 text-sm font-semibold uppercase tracking-wide text-neutral-500">
            Información general
          </h2>
          <dl className="space-y-2 text-sm">
            <div className="flex justify-between">
              <dt className="text-neutral-500">Tipo</dt>
              <dd className="text-neutral-900">{periodo.tipo_periodo}</dd>
            </div>
            <div className="flex justify-between">
              <dt className="text-neutral-500">Fecha inicio</dt>
              <dd className="text-neutral-900">{formatDate(periodo.fecha_inicio)}</dd>
            </div>
            <div className="flex justify-between">
              <dt className="text-neutral-500">Fecha fin</dt>
              <dd className="text-neutral-900">{formatDate(periodo.fecha_fin)}</dd>
            </div>
            {periodo.fecha_pago && (
              <div className="flex justify-between">
                <dt className="text-neutral-500">Fecha pago</dt>
                <dd className="text-neutral-900">{formatDate(periodo.fecha_pago)}</dd>
              </div>
            )}
            <div className="flex justify-between">
              <dt className="text-neutral-500">Empleados</dt>
              <dd className="text-neutral-900">{periodo.total_empleados}</dd>
            </div>
          </dl>
        </div>

        {/* Totales */}
        <div className="rounded-lg border border-neutral-200 bg-white p-5 shadow-sm">
          <h2 className="mb-4 text-sm font-semibold uppercase tracking-wide text-neutral-500">
            Totales
          </h2>
          <dl className="space-y-2 text-sm">
            <div className="flex justify-between">
              <dt className="text-neutral-500">Total devengado</dt>
              <dd className="text-neutral-900">{formatCOP(periodo.total_devengado)}</dd>
            </div>
            <div className="flex justify-between">
              <dt className="text-neutral-500">Total deducciones</dt>
              <dd className="text-neutral-900">{formatCOP(periodo.total_deducciones)}</dd>
            </div>
            <div className="flex justify-between border-t border-neutral-200 pt-2">
              <dt className="font-medium text-neutral-700">Neto a pagar</dt>
              <dd className="font-semibold text-neutral-900">{formatCOP(periodo.total_neto)}</dd>
            </div>
          </dl>
        </div>
      </div>
    </div>
  )
}
