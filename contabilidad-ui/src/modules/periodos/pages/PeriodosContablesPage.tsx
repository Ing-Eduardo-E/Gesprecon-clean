import { useListarPeriodos, useCerrarPeriodo, useAbrirPeriodo } from '../hooks/usePeriodosCont'
import { LoadingFallback } from '@/shared/components/LoadingFallback'
import { usePermiso } from '@/shared/hooks/usePermiso'
import { formatDate } from '@/shared/lib/format'
import type { PeriodoContable } from '../services/periodosContService'

const MESES = [
  '', 'Enero', 'Febrero', 'Marzo', 'Abril', 'Mayo', 'Junio',
  'Julio', 'Agosto', 'Septiembre', 'Octubre', 'Noviembre', 'Diciembre',
]

const BADGE: Record<string, string> = {
  ABIERTO:  'bg-green-100 text-green-700',
  CERRADO:  'bg-neutral-100 text-neutral-500',
  EN_CIERRE:'bg-yellow-100 text-yellow-700',
}

function PeriodoRow({
  periodo,
  canClose,
  canOpen,
  onClose,
  onOpen,
}: {
  periodo: PeriodoContable
  canClose: boolean
  canOpen: boolean
  onClose: (id: number) => void
  onOpen: (id: number) => void
}) {
  const mes = MESES[periodo.mes] ?? String(periodo.mes)
  const badge = BADGE[periodo.estado] ?? 'bg-neutral-100 text-neutral-500'

  return (
    <tr className="border-b border-neutral-100 hover:bg-neutral-50">
      <td className="px-4 py-2 text-sm font-medium text-neutral-900">
        {mes} {periodo.anio}
      </td>
      <td className="px-4 py-2 text-sm text-neutral-500">{formatDate(periodo.fecha_inicio)}</td>
      <td className="px-4 py-2 text-sm text-neutral-500">{formatDate(periodo.fecha_fin)}</td>
      <td className="px-4 py-2 text-sm">
        <span className={`rounded-full px-2 py-0.5 text-xs font-medium ${badge}`}>
          {periodo.estado}
        </span>
      </td>
      <td className="px-4 py-2 text-sm text-neutral-500">
        {periodo.fecha_cierre ? formatDate(periodo.fecha_cierre) : '—'}
      </td>
      <td className="px-4 py-2 text-sm">
        {periodo.estado === 'ABIERTO' && canClose && (
          <button
            onClick={() => onClose(periodo.id)}
            className="rounded px-2 py-1 text-xs font-medium text-amber-700 hover:bg-amber-50"
          >
            Cerrar
          </button>
        )}
        {periodo.estado === 'CERRADO' && canOpen && (
          <button
            onClick={() => onOpen(periodo.id)}
            className="rounded px-2 py-1 text-xs font-medium text-green-700 hover:bg-green-50"
          >
            Abrir
          </button>
        )}
      </td>
    </tr>
  )
}

export function PeriodosContablesPage() {
  const { data, isLoading, isError } = useListarPeriodos()
  const cerrar = useCerrarPeriodo()
  const abrir = useAbrirPeriodo()
  const canClose = usePermiso('contabilidad.periodos.cerrar')
  const canOpen = usePermiso('contabilidad.periodos.abrir')

  if (isLoading) return <LoadingFallback text="Cargando períodos contables..." />

  if (isError) {
    return (
      <div className="rounded-md border border-red-200 bg-red-50 p-4 text-sm text-red-700">
        Error al cargar los períodos contables.
      </div>
    )
  }

  const periodos = data?.results ?? []

  return (
    <div className="space-y-4">
      <header>
        <h1 className="text-2xl font-bold text-neutral-900">Períodos Contables</h1>
        <p className="text-sm text-neutral-500">{data?.count ?? 0} períodos registrados</p>
      </header>

      <div className="overflow-x-auto rounded-lg border border-neutral-200 bg-white">
        <table className="w-full text-left">
          <thead className="border-b border-neutral-200 bg-neutral-50">
            <tr>
              {['Período', 'Inicio', 'Fin', 'Estado', 'Cierre', 'Acciones'].map((h) => (
                <th
                  key={h}
                  className="px-4 py-3 text-xs font-medium uppercase tracking-wide text-neutral-500"
                >
                  {h}
                </th>
              ))}
            </tr>
          </thead>
          <tbody>
            {periodos.length === 0 ? (
              <tr>
                <td colSpan={6} className="py-8 text-center text-sm text-neutral-400">
                  No hay períodos registrados
                </td>
              </tr>
            ) : (
              periodos.map((p) => (
                <PeriodoRow
                  key={p.id}
                  periodo={p}
                  canClose={canClose}
                  canOpen={canOpen}
                  onClose={(id) => cerrar.mutate(id)}
                  onOpen={(id) => abrir.mutate(id)}
                />
              ))
            )}
          </tbody>
        </table>
      </div>
    </div>
  )
}
