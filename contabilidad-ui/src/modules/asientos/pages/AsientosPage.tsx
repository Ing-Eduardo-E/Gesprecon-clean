import { Link } from 'react-router-dom'
import { useListarAsientos } from '../hooks/useAsientos'
import { LoadingFallback } from '@/shared/components/LoadingFallback'
import { formatDate, formatCOP } from '@/shared/lib/format'
import type { AsientoContable, ListarAsientosParams } from '../services/asientosService'
import { useState } from 'react'

const BADGE: Record<string, string> = {
  BORRADOR:  'bg-yellow-100 text-yellow-700',
  APROBADO:  'bg-green-100 text-green-700',
  ANULADO:   'bg-red-100 text-red-600',
  CONTABILIZADO: 'bg-blue-100 text-blue-700',
}

function AsientoRow({ asiento }: { asiento: AsientoContable }) {
  const badge = BADGE[asiento.estado] ?? 'bg-neutral-100 text-neutral-500'
  return (
    <tr className="border-b border-neutral-100 hover:bg-neutral-50">
      <td className="px-4 py-2 font-mono text-sm text-neutral-700">
        <Link
          to={`/asientos/${asiento.id}`}
          className="text-primary-600 hover:underline"
        >
          {asiento.numero}
        </Link>
      </td>
      <td className="px-4 py-2 text-sm text-neutral-500">{asiento.tipo}</td>
      <td className="px-4 py-2 text-sm text-neutral-500">{formatDate(asiento.fecha)}</td>
      <td className="px-4 py-2 text-sm text-neutral-700">{asiento.descripcion}</td>
      <td className="px-4 py-2 text-sm text-neutral-500">{asiento.periodo_nombre}</td>
      <td className="px-4 py-2 text-right text-sm text-neutral-700">
        {formatCOP(asiento.total_debito)}
      </td>
      <td className="px-4 py-2 text-sm">
        <span className={`rounded-full px-2 py-0.5 text-xs font-medium ${badge}`}>
          {asiento.estado}
        </span>
      </td>
    </tr>
  )
}

export function AsientosPage() {
  const [filters, setFilters] = useState<ListarAsientosParams>({})
  const { data, isLoading, isError } = useListarAsientos(filters)

  if (isLoading) return <LoadingFallback text="Cargando asientos contables..." />

  if (isError) {
    return (
      <div className="rounded-md border border-red-200 bg-red-50 p-4 text-sm text-red-700">
        Error al cargar los asientos contables.
      </div>
    )
  }

  const asientos = data?.results ?? []

  return (
    <div className="space-y-4">
      <header className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold text-neutral-900">Asientos Contables</h1>
          <p className="text-sm text-neutral-500">{data?.count ?? 0} asientos registrados</p>
        </div>
        <Link
          to="/asientos/nuevo"
          className="rounded-md bg-primary-600 px-4 py-2 text-sm font-medium text-white hover:bg-primary-700"
        >
          Nuevo asiento
        </Link>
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
              estado: e.target.value as ListarAsientosParams['estado'] || undefined,
            }))
          }
        >
          <option value="">Todos los estados</option>
          <option value="BORRADOR">Borrador</option>
          <option value="APROBADO">Aprobado</option>
          <option value="ANULADO">Anulado</option>
          <option value="CONTABILIZADO">Contabilizado</option>
        </select>

        <select
          title="Tipo"
          className="rounded-md border border-neutral-300 px-3 py-1.5 text-sm"
          value={filters.tipo ?? ''}
          onChange={(e) =>
            setFilters((f) => ({
              ...f,
              tipo: e.target.value as ListarAsientosParams['tipo'] || undefined,
            }))
          }
        >
          <option value="">Todos los tipos</option>
          <option value="MANUAL">Manual</option>
          <option value="NOMINA">Nómina</option>
          <option value="CIERRE">Cierre</option>
          <option value="APERTURA">Apertura</option>
        </select>

        <input
          type="date"
          className="rounded-md border border-neutral-300 px-3 py-1.5 text-sm"
          value={filters.fecha_desde ?? ''}
          onChange={(e) => setFilters((f) => ({ ...f, fecha_desde: e.target.value || undefined }))}
          placeholder="Desde"
        />
        <input
          type="date"
          className="rounded-md border border-neutral-300 px-3 py-1.5 text-sm"
          value={filters.fecha_hasta ?? ''}
          onChange={(e) => setFilters((f) => ({ ...f, fecha_hasta: e.target.value || undefined }))}
          placeholder="Hasta"
        />
      </div>

      <div className="overflow-x-auto rounded-lg border border-neutral-200 bg-white">
        <table className="w-full text-left">
          <thead className="border-b border-neutral-200 bg-neutral-50">
            <tr>
              {['Número', 'Tipo', 'Fecha', 'Descripción', 'Período', 'Total Débito', 'Estado'].map(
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
            {asientos.length === 0 ? (
              <tr>
                <td colSpan={7} className="py-8 text-center text-sm text-neutral-400">
                  No hay asientos contables para los filtros seleccionados
                </td>
              </tr>
            ) : (
              asientos.map((a) => <AsientoRow key={a.id} asiento={a} />)
            )}
          </tbody>
        </table>
      </div>
    </div>
  )
}
