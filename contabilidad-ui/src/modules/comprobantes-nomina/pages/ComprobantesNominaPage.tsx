import { useState } from 'react'
import {
  useComprobantesNomina,
  useContabilizarComprobanteNomina,
} from '../hooks/useComprobantesNomina'
import { LoadingFallback } from '@/shared/components/LoadingFallback'
import { usePermiso } from '@/shared/hooks/usePermiso'
import { formatDate, formatCOP } from '@/shared/lib/format'
import type { ComprobanteNomina, ListarComprobantesNominaParams } from '../services/comprobantesNominaService'

const BADGE: Record<string, string> = {
  PENDIENTE:      'bg-yellow-100 text-yellow-700',
  CONTABILIZADO:  'bg-green-100 text-green-700',
  ANULADO:        'bg-red-100 text-red-600',
}

function ComprobanteRow({
  comp,
  canContabilizar,
  onContabilizar,
}: {
  comp: ComprobanteNomina
  canContabilizar: boolean
  onContabilizar: (id: number) => void
}) {
  const badge = BADGE[comp.estado] ?? 'bg-neutral-100 text-neutral-500'
  return (
    <tr className="border-b border-neutral-100 hover:bg-neutral-50">
      <td className="px-4 py-2 font-mono text-sm text-neutral-700">{comp.numero}</td>
      <td className="px-4 py-2 text-sm text-neutral-500">{comp.periodo_nomina_nombre}</td>
      <td className="px-4 py-2 text-sm text-neutral-500">{formatDate(comp.fecha)}</td>
      <td className="px-4 py-2 text-right font-mono text-sm text-green-700">
        {formatCOP(comp.total_debito)}
      </td>
      <td className="px-4 py-2 text-sm">
        <span className={`rounded-full px-2 py-0.5 text-xs font-medium ${badge}`}>
          {comp.estado}
        </span>
      </td>
      <td className="px-4 py-2 text-sm text-neutral-500">
        {comp.asiento_numero ? (
          <span className="font-mono text-primary-600">{comp.asiento_numero}</span>
        ) : (
          '—'
        )}
      </td>
      <td className="px-4 py-2 text-sm">
        {comp.estado === 'PENDIENTE' && canContabilizar && (
          <button
            onClick={() => onContabilizar(comp.id)}
            className="rounded-md bg-primary-600 px-2 py-1 text-xs text-white hover:bg-primary-700"
          >
            Contabilizar
          </button>
        )}
      </td>
    </tr>
  )
}

export function ComprobantesNominaPage() {
  const [filters, setFilters] = useState<ListarComprobantesNominaParams>({})
  const { data, isLoading, isError } = useComprobantesNomina(filters)
  const contabilizar = useContabilizarComprobanteNomina()
  const canContabilizar = usePermiso('contabilidad.asientos.crear')

  if (isLoading) return <LoadingFallback text="Cargando comprobantes de nómina..." />

  if (isError) {
    return (
      <div className="rounded-md border border-red-200 bg-red-50 p-4 text-sm text-red-700">
        Error al cargar los comprobantes de nómina.
      </div>
    )
  }

  const comprobantes = data?.results ?? []

  return (
    <div className="space-y-4">
      <header>
        <h1 className="text-2xl font-bold text-neutral-900">Comprobantes de Nómina</h1>
        <p className="text-sm text-neutral-500">{data?.count ?? 0} comprobantes</p>
      </header>

      {/* Filtros */}
      <div className="flex flex-wrap gap-3 rounded-lg border border-neutral-200 bg-white p-4">
        <select
          title="Estado"
          className="rounded-md border border-neutral-300 px-3 py-1.5 text-sm"
          value={filters.estado ?? ''}
          onChange={(e) =>
            setFilters((f) => ({
              ...f,
              estado: e.target.value as ListarComprobantesNominaParams['estado'] || undefined,
            }))
          }
        >
          <option value="">Todos los estados</option>
          <option value="PENDIENTE">Pendiente</option>
          <option value="CONTABILIZADO">Contabilizado</option>
          <option value="ANULADO">Anulado</option>
        </select>
        <input
          type="date"
          title="Fecha desde"
          className="rounded-md border border-neutral-300 px-3 py-1.5 text-sm"
          value={filters.fecha_desde ?? ''}
          onChange={(e) => setFilters((f) => ({ ...f, fecha_desde: e.target.value || undefined }))}
        />
        <input
          type="date"
          title="Fecha hasta"
          className="rounded-md border border-neutral-300 px-3 py-1.5 text-sm"
          value={filters.fecha_hasta ?? ''}
          onChange={(e) => setFilters((f) => ({ ...f, fecha_hasta: e.target.value || undefined }))}
        />
      </div>

      <div className="overflow-x-auto rounded-lg border border-neutral-200 bg-white">
        <table className="w-full text-left">
          <thead className="border-b border-neutral-200 bg-neutral-50">
            <tr>
              {['Número', 'Período Nómina', 'Fecha', 'Total Débito', 'Estado', 'Asiento', 'Acción'].map(
                (h) => (
                  <th
                    key={h}
                    className="px-4 py-3 text-xs font-medium uppercase tracking-wide text-neutral-500"
                  >
                    {h}
                  </th>
                ),
              )}
            </tr>
          </thead>
          <tbody>
            {comprobantes.length === 0 ? (
              <tr>
                <td colSpan={7} className="py-8 text-center text-sm text-neutral-400">
                  No hay comprobantes de nómina
                </td>
              </tr>
            ) : (
              comprobantes.map((c) => (
                <ComprobanteRow
                  key={c.id}
                  comp={c}
                  canContabilizar={canContabilizar}
                  onContabilizar={(id) => contabilizar.mutate(id)}
                />
              ))
            )}
          </tbody>
        </table>
      </div>
    </div>
  )
}
