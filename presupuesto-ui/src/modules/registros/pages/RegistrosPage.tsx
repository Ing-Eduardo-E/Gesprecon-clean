import { Link } from 'react-router-dom'
import { PlusCircle } from 'lucide-react'
import { useListarRPs } from '../hooks/use-rps'
import { useRpFiltros } from '@/shared/stores/presupuesto-filtros-store'
import { LoadingFallback } from '@/shared/components/LoadingFallback'
import { formatCOP, formatFechaCol } from '@/shared/lib/format'
import type { EstadoRP } from '@/types'

const ESTADO_LABELS: Record<EstadoRP, string> = {
  BORRADOR: 'Borrador',
  EXPEDIDO: 'Expedido',
  EJECUTADO: 'Ejecutado',
  ANULADO: 'Anulado',
}

const ESTADO_COLORS: Record<EstadoRP, string> = {
  BORRADOR: 'bg-yellow-50 text-yellow-700 ring-yellow-100',
  EXPEDIDO: 'bg-blue-50 text-blue-700 ring-blue-100',
  EJECUTADO: 'bg-green-50 text-green-700 ring-green-100',
  ANULADO: 'bg-red-50 text-red-700 ring-red-100',
}

export function RegistrosPage() {
  const { filtros, setFiltros } = useRpFiltros()
  const { data, isLoading, isError } = useListarRPs(filtros)

  return (
    <div className="space-y-4">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-xl font-semibold text-neutral-900">Registros Presupuestales</h1>
          <p className="mt-0.5 text-sm text-neutral-500">
            Decreto 111/1996 Arts. 76-80 — CDP → <strong>RP</strong> → OP → PP
          </p>
        </div>
        <Link
          to="/registros/crear"
          className="inline-flex items-center gap-2 rounded-md bg-primary-600 px-4 py-2 text-sm font-medium text-white hover:bg-primary-700"
        >
          <PlusCircle className="h-4 w-4" />
          Nuevo RP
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
          onChange={(e) => setFiltros({ estado: (e.target.value as EstadoRP) || '', page: 1 })}
          className="h-9 rounded-md border border-neutral-300 px-3 text-sm focus:outline-none focus:ring-2 focus:ring-primary-500"
        >
          <option value="">Todos los estados</option>
          {(Object.keys(ESTADO_LABELS) as EstadoRP[]).map((k) => (
            <option key={k} value={k}>
              {ESTADO_LABELS[k]}
            </option>
          ))}
        </select>
      </div>

      {isLoading ? (
        <LoadingFallback text="Cargando RPs…" />
      ) : isError ? (
        <p className="text-sm text-red-600">Error al cargar los RPs.</p>
      ) : (
        <div className="overflow-auto rounded-lg border border-neutral-200 bg-white">
          <table className="min-w-full text-sm">
            <thead className="bg-neutral-50">
              <tr>
                {['Número', 'Fecha', 'Beneficiario', 'Valor total', 'Disponible', 'Estado', ''].map(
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
              {(data?.results ?? []).map((rp) => (
                <tr key={rp.id} className="hover:bg-neutral-50">
                  <td className="px-4 py-3 font-mono font-medium text-primary-600">
                    {rp.numero_rp}
                  </td>
                  <td className="px-4 py-3 text-neutral-700">
                    {formatFechaCol(rp.fecha_expedicion)}
                  </td>
                  <td className="px-4 py-3 text-neutral-700">
                    {rp.beneficiario?.nombre ?? '—'}
                  </td>
                  <td className="px-4 py-3">{formatCOP(rp.valor_total)}</td>
                  <td className="px-4 py-3">{formatCOP(rp.valor_disponible)}</td>
                  <td className="px-4 py-3">
                    <span
                      className={`inline-flex rounded-full px-2 py-0.5 text-xs font-medium ring-1 ring-inset ${ESTADO_COLORS[rp.estado]}`}
                    >
                      {ESTADO_LABELS[rp.estado]}
                    </span>
                  </td>
                  <td className="px-4 py-3 text-right">
                    <Link
                      to={`/registros/${rp.id}`}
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
                    No se encontraron RPs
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
