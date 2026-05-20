import { Link } from 'react-router-dom'
import { PlusCircle } from 'lucide-react'
import { useListarCDPs } from '../hooks/use-cdps'
import { useCdpFiltros } from '@/shared/stores/presupuesto-filtros-store'
import { LoadingFallback } from '@/shared/components/LoadingFallback'
import { formatCOP, formatFechaCol } from '@/shared/lib/format'
import type { EstadoCDP } from '@/types'

const ESTADO_LABELS: Record<EstadoCDP, string> = {
  ELABORADO: 'Elaborado',
  CERTIFICADO: 'Certificado',
  ANULADO: 'Anulado',
  EXPIRADO: 'Expirado',
}

const ESTADO_COLORS: Record<EstadoCDP, string> = {
  ELABORADO: 'bg-yellow-50 text-yellow-700 ring-yellow-100',
  CERTIFICADO: 'bg-green-50 text-green-700 ring-green-100',
  ANULADO: 'bg-red-50 text-red-700 ring-red-100',
  EXPIRADO: 'bg-neutral-100 text-neutral-500 ring-neutral-200',
}

export function DisponibilidadesPage() {
  const { filtros, setFiltros } = useCdpFiltros()
  const { data, isLoading, isError } = useListarCDPs(filtros)

  return (
    <div className="space-y-4">
      {/* Cabecera */}
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-xl font-semibold text-neutral-900">
            Certificados de Disponibilidad Presupuestal
          </h1>
          <p className="mt-0.5 text-sm text-neutral-500">
            Decreto 111/1996 Art. 71 — Ciclo: <strong>CDP</strong> → RP → OP → PP
          </p>
        </div>
        <Link
          to="/disponibilidades/crear"
          className="inline-flex items-center gap-2 rounded-md bg-primary-600 px-4 py-2 text-sm font-medium text-white hover:bg-primary-700"
        >
          <PlusCircle className="h-4 w-4" />
          Nuevo CDP
        </Link>
      </div>

      {/* Filtros */}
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
          onChange={(e) => setFiltros({ estado: (e.target.value as EstadoCDP) || '', page: 1 })}
          className="h-9 rounded-md border border-neutral-300 px-3 text-sm focus:outline-none focus:ring-2 focus:ring-primary-500"
        >
          <option value="">Todos los estados</option>
          {(Object.keys(ESTADO_LABELS) as EstadoCDP[]).map((k) => (
            <option key={k} value={k}>
              {ESTADO_LABELS[k]}
            </option>
          ))}
        </select>
      </div>

      {/* Tabla */}
      {isLoading ? (
        <LoadingFallback text="Cargando CDPs…" />
      ) : isError ? (
        <p className="text-sm text-red-600">Error al cargar los CDPs. Intenta de nuevo.</p>
      ) : (
        <div className="overflow-auto rounded-lg border border-neutral-200 bg-white">
          <table className="min-w-full text-sm">
            <thead className="bg-neutral-50">
              <tr>
                {['Número', 'Fecha', 'Valor total', 'Comprometido', 'Disponible', 'Estado', ''].map(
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
              {(data?.results ?? []).map((cdp) => (
                <tr key={cdp.id} className="hover:bg-neutral-50">
                  <td className="px-4 py-3 font-mono font-medium text-primary-600">
                    {cdp.numero_cdp}
                  </td>
                  <td className="px-4 py-3 text-neutral-700">
                    {formatFechaCol(cdp.fecha_expedicion)}
                  </td>
                  <td className="px-4 py-3 text-neutral-900">{formatCOP(cdp.valor_total)}</td>
                  <td className="px-4 py-3 text-neutral-900">{formatCOP(cdp.valor_comprometido)}</td>
                  <td className="px-4 py-3 text-neutral-900">{formatCOP(cdp.valor_disponible)}</td>
                  <td className="px-4 py-3">
                    <span
                      className={`inline-flex items-center rounded-full px-2 py-0.5 text-xs font-medium ring-1 ring-inset ${ESTADO_COLORS[cdp.estado]}`}
                    >
                      {ESTADO_LABELS[cdp.estado]}
                    </span>
                  </td>
                  <td className="px-4 py-3 text-right">
                    <Link
                      to={`/disponibilidades/${cdp.id}`}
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
                    No se encontraron CDPs
                  </td>
                </tr>
              )}
            </tbody>
          </table>
        </div>
      )}

      {/* Paginación simple */}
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
