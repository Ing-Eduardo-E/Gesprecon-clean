import { usePeriodos } from '../hooks/usePeriodos'
import { useFiltrosPeriodos } from '@/shared/stores/filtros-periodos-store'
import { LoadingFallback } from '@/shared/components/LoadingFallback'
import { formatDate, formatCOP } from '@/shared/lib/format'
import { Link } from 'react-router-dom'

const ESTADO_COLORS: Record<string, string> = {
  BORRADOR: 'bg-neutral-100 text-neutral-600',
  EN_CALCULO: 'bg-yellow-100 text-yellow-700',
  CALCULADO: 'bg-blue-100 text-blue-700',
  APROBADO: 'bg-green-100 text-green-700',
  PAGADO: 'bg-emerald-100 text-emerald-700',
  CERRADO: 'bg-neutral-200 text-neutral-500',
  ANULADO: 'bg-red-100 text-red-600',
}

export default function PeriodosPage() {
  const { filtros, setFiltros, resetFiltros } = useFiltrosPeriodos()
  const { data, isLoading, isError } = usePeriodos(filtros)

  return (
    <div className="flex flex-col gap-6">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-xl font-semibold text-neutral-900">Períodos de Nómina</h1>
          <p className="mt-1 text-sm text-neutral-500">
            {data ? `${data.count} períodos encontrados` : 'Liquidaciones por período'}
          </p>
        </div>
      </div>

      {/* Filtros */}
      <div className="flex flex-wrap items-center gap-3">
        <input
          type="search"
          placeholder="Buscar período..."
          value={filtros.search}
          onChange={(e) => setFiltros({ search: e.target.value })}
          className="h-9 w-60 rounded-md border border-neutral-300 px-3 text-sm focus:border-primary-500 focus:outline-none"
        />
        <select
          title="Tipo de período"
          value={filtros.tipo_periodo}
          onChange={(e) => setFiltros({ tipo_periodo: e.target.value })}
          className="h-9 rounded-md border border-neutral-300 px-2 text-sm focus:border-primary-500 focus:outline-none"
        >
          <option value="">Todos los tipos</option>
          <option value="MENSUAL">Mensual</option>
          <option value="QUINCENAL">Quincenal</option>
          <option value="PRIMA">Prima</option>
          <option value="CESANTIAS">Cesantías</option>
          <option value="LIQUIDACION">Liquidación</option>
          <option value="VACACIONES">Vacaciones</option>
        </select>
        <select
          title="Estado"
          value={filtros.estado}
          onChange={(e) => setFiltros({ estado: e.target.value })}
          className="h-9 rounded-md border border-neutral-300 px-2 text-sm focus:border-primary-500 focus:outline-none"
        >
          <option value="">Todos los estados</option>
          <option value="BORRADOR">Borrador</option>
          <option value="EN_CALCULO">En cálculo</option>
          <option value="CALCULADO">Calculado</option>
          <option value="APROBADO">Aprobado</option>
          <option value="PAGADO">Pagado</option>
          <option value="CERRADO">Cerrado</option>
          <option value="ANULADO">Anulado</option>
        </select>
        <button
          type="button"
          onClick={resetFiltros}
          className="h-9 rounded-md border border-neutral-300 px-3 text-sm text-neutral-600 hover:bg-neutral-50"
        >
          Limpiar
        </button>
      </div>

      {isLoading && <LoadingFallback text="Cargando períodos..." />}

      {isError && (
        <div className="rounded-lg border border-red-200 bg-red-50 p-4 text-sm text-red-700">
          Error al cargar períodos. Intenta nuevamente.
        </div>
      )}

      {!isLoading && !isError && data && (
        <div className="overflow-hidden rounded-lg border border-neutral-200 bg-white shadow-sm">
          <table className="w-full text-sm">
            <thead className="border-b border-neutral-200 bg-neutral-50">
              <tr>
                <th className="px-4 py-3 text-left font-medium text-neutral-600">Período</th>
                <th className="px-4 py-3 text-left font-medium text-neutral-600">Tipo</th>
                <th className="px-4 py-3 text-left font-medium text-neutral-600">Rango</th>
                <th className="px-4 py-3 text-right font-medium text-neutral-600">Neto a pagar</th>
                <th className="px-4 py-3 text-left font-medium text-neutral-600">Estado</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-neutral-100">
              {data.results.map((periodo) => (
                <tr key={periodo.id} className="hover:bg-neutral-50">
                  <td className="px-4 py-3">
                    <Link
                      to={`/liquidacion/${periodo.id}`}
                      className="font-medium text-primary-600 hover:underline"
                    >
                      {periodo.nombre}
                    </Link>
                  </td>
                  <td className="px-4 py-3 text-neutral-600">{periodo.tipo_periodo}</td>
                  <td className="px-4 py-3 text-neutral-600">
                    {formatDate(periodo.fecha_inicio)} – {formatDate(periodo.fecha_fin)}
                  </td>
                  <td className="px-4 py-3 text-right font-medium text-neutral-900">
                    {formatCOP(periodo.total_neto)}
                  </td>
                  <td className="px-4 py-3">
                    <span
                      className={`rounded-full px-2 py-0.5 text-xs font-medium ${ESTADO_COLORS[periodo.estado] ?? 'bg-neutral-100 text-neutral-600'}`}
                    >
                      {periodo.estado}
                    </span>
                  </td>
                </tr>
              ))}
              {data.results.length === 0 && (
                <tr>
                  <td colSpan={5} className="px-4 py-8 text-center text-neutral-400">
                    No hay períodos con los filtros aplicados.
                  </td>
                </tr>
              )}
            </tbody>
          </table>

          {(data.previous || data.next) && (
            <div className="flex items-center justify-between border-t border-neutral-200 px-4 py-3">
              <button
                type="button"
                disabled={!data.previous}
                onClick={() => setFiltros({ page: filtros.page - 1 })}
                className="text-sm text-primary-600 disabled:text-neutral-400"
              >
                ← Anterior
              </button>
              <span className="text-sm text-neutral-500">Página {filtros.page}</span>
              <button
                type="button"
                disabled={!data.next}
                onClick={() => setFiltros({ page: filtros.page + 1 })}
                className="text-sm text-primary-600 disabled:text-neutral-400"
              >
                Siguiente →
              </button>
            </div>
          )}
        </div>
      )}
    </div>
  )
}
