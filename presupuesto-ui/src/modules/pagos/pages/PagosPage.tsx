import { Link } from 'react-router-dom'
import { PlusCircle } from 'lucide-react'
import { useListarPPs } from '../hooks/use-pps'
import { usePpFiltros } from '@/shared/stores/presupuesto-filtros-store'
import { LoadingFallback } from '@/shared/components/LoadingFallback'
import { formatCOP, formatFechaCol } from '@/shared/lib/format'
import type { EstadoPP } from '@/types'

const ESTADO_LABELS: Record<EstadoPP, string> = {
  BORRADOR: 'Borrador',
  PAGADA: 'Pagada',
  ANULADA: 'Anulada',
}

const ESTADO_COLORS: Record<EstadoPP, string> = {
  BORRADOR: 'bg-yellow-50 text-yellow-700 ring-yellow-100',
  PAGADA: 'bg-green-50 text-green-700 ring-green-100',
  ANULADA: 'bg-red-50 text-red-700 ring-red-100',
}

export function PagosPage() {
  const { filtros, setFiltros } = usePpFiltros()
  const { data, isLoading, isError } = useListarPPs(filtros)

  return (
    <div className="space-y-4">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-xl font-semibold text-neutral-900">Pagos Presupuestales</h1>
          <p className="mt-0.5 text-sm text-neutral-500">
            CDP → RP → OP → <strong>PP</strong>
          </p>
        </div>
        <Link
          to="/pagos/crear"
          className="inline-flex items-center gap-2 rounded-md bg-primary-600 px-4 py-2 text-sm font-medium text-white hover:bg-primary-700"
        >
          <PlusCircle className="h-4 w-4" />
          Nuevo PP
        </Link>
      </div>

      <div className="flex flex-wrap gap-3">
        <input
          type="text"
          placeholder="Buscar por número o beneficiario…"
          value={filtros.search ?? ''}
          onChange={(e) => setFiltros({ search: e.target.value, page: 1 })}
          className="h-9 w-72 rounded-md border border-neutral-300 px-3 text-sm focus:outline-none focus:ring-2 focus:ring-primary-500"
        />
        <select
          aria-label="Filtrar por estado"
          value={filtros.estado ?? ''}
          onChange={(e) => setFiltros({ estado: (e.target.value as EstadoPP) || '', page: 1 })}
          className="h-9 rounded-md border border-neutral-300 px-3 text-sm focus:outline-none focus:ring-2 focus:ring-primary-500"
        >
          <option value="">Todos los estados</option>
          {(Object.keys(ESTADO_LABELS) as EstadoPP[]).map((k) => (
            <option key={k} value={k}>
              {ESTADO_LABELS[k]}
            </option>
          ))}
        </select>
      </div>

      {isLoading ? (
        <LoadingFallback text="Cargando PPs…" />
      ) : isError ? (
        <p className="text-sm text-red-600">Error al cargar los pagos.</p>
      ) : (
        <div className="overflow-auto rounded-lg border border-neutral-200 bg-white">
          <table className="min-w-full text-sm">
            <thead className="bg-neutral-50">
              <tr>
                {['Número', 'Fecha pago', 'Beneficiario', 'OP vinculada', 'Valor total', 'Estado', ''].map(
                  (h) => (
                    <th
                      key={h}
                      className="px-4 py-3 text-left text-xs font-semibold uppercase tracking-wide text-neutral-500"
                    >
                      {h}
                    </th>
                  ),
                )}
              </tr>
            </thead>
            <tbody className="divide-y divide-neutral-100">
              {(data?.results ?? []).map((pp) => (
                <tr key={pp.id} className="hover:bg-neutral-50">
                  <td className="px-4 py-3 font-mono font-medium text-primary-600">
                    {pp.numero_pp}
                  </td>
                  <td className="px-4 py-3 text-neutral-700">{formatFechaCol(pp.fecha_pago)}</td>
                  <td className="px-4 py-3 text-neutral-700">
                    {pp.beneficiario?.nombre ?? '—'}
                  </td>
                  <td className="px-4 py-3 font-mono text-neutral-600">
                    <Link
                      to={`/obligaciones/${pp.op.id}`}
                      className="hover:text-primary-600 hover:underline"
                    >
                      {pp.op.numero_op}
                    </Link>
                  </td>
                  <td className="px-4 py-3">{formatCOP(pp.valor_total)}</td>
                  <td className="px-4 py-3">
                    <span
                      className={`inline-flex rounded-full px-2 py-0.5 text-xs font-medium ring-1 ring-inset ${ESTADO_COLORS[pp.estado]}`}
                    >
                      {ESTADO_LABELS[pp.estado]}
                    </span>
                  </td>
                  <td className="px-4 py-3 text-right">
                    <Link
                      to={`/pagos/${pp.id}`}
                      className="text-xs font-medium text-primary-600 hover:underline"
                    >
                      Ver
                    </Link>
                  </td>
                </tr>
              ))}
              {data?.results.length === 0 && (
                <tr>
                  <td colSpan={7} className="px-4 py-8 text-center text-neutral-400">
                    No se encontraron pagos
                  </td>
                </tr>
              )}
            </tbody>
          </table>
        </div>
      )}

      {data && data.count > (filtros.page_size ?? 20) && (
        <div className="flex items-center justify-between text-sm text-neutral-500">
          <span>
            {data.count} registros — página {filtros.page ?? 1}
          </span>
          <div className="flex gap-2">
            <button
              disabled={!data.previous}
              onClick={() => setFiltros({ page: (filtros.page ?? 1) - 1 })}
              className="rounded border border-neutral-300 px-3 py-1 hover:bg-neutral-50 disabled:opacity-40"
            >
              Anterior
            </button>
            <button
              disabled={!data.next}
              onClick={() => setFiltros({ page: (filtros.page ?? 1) + 1 })}
              className="rounded border border-neutral-300 px-3 py-1 hover:bg-neutral-50 disabled:opacity-40"
            >
              Siguiente
            </button>
          </div>
        </div>
      )}
    </div>
  )
}
