import { useNovedades } from '../hooks/useNovedades'
import { useFiltrosNovedades } from '@/shared/stores/filtros-novedades-store'
import { LoadingFallback } from '@/shared/components/LoadingFallback'
import { formatDate } from '@/shared/lib/format'

const ESTADO_COLORS: Record<string, string> = {
  PENDIENTE: 'bg-yellow-100 text-yellow-700',
  APROBADA: 'bg-green-100 text-green-700',
  RECHAZADA: 'bg-red-100 text-red-600',
  APLICADA: 'bg-blue-100 text-blue-700',
}

export default function NovedadesPage() {
  const { filtros, setFiltros, resetFiltros } = useFiltrosNovedades()
  const { data, isLoading, isError } = useNovedades(filtros)

  return (
    <div className="flex flex-col gap-6">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-xl font-semibold text-neutral-900">Novedades</h1>
          <p className="mt-1 text-sm text-neutral-500">
            {data ? `${data.count} novedades encontradas` : 'Novedades de nómina'}
          </p>
        </div>
      </div>

      {/* Filtros */}
      <div className="flex flex-wrap items-center gap-3">
        <input
          type="search"
          placeholder="Buscar novedad..."
          value={filtros.search}
          onChange={(e) => setFiltros({ search: e.target.value })}
          className="h-9 w-60 rounded-md border border-neutral-300 px-3 text-sm focus:border-primary-500 focus:outline-none"
        />
        <select
          title="Tipo de novedad"
          value={filtros.tipo_novedad}
          onChange={(e) => setFiltros({ tipo_novedad: e.target.value })}
          className="h-9 rounded-md border border-neutral-300 px-2 text-sm focus:border-primary-500 focus:outline-none"
        >
          <option value="">Todos los tipos</option>
          <option value="INCAPACIDAD">Incapacidad</option>
          <option value="LICENCIA">Licencia</option>
          <option value="VACACIONES">Vacaciones</option>
          <option value="HORA_EXTRA">Hora Extra</option>
          <option value="RECARGO">Recargo</option>
          <option value="DESCUENTO">Descuento</option>
          <option value="EMBARGO">Embargo</option>
          <option value="BONIFICACION">Bonificación</option>
          <option value="AUXILIO">Auxilio</option>
          <option value="OTRO">Otro</option>
        </select>
        <select
          title="Estado"
          value={filtros.estado}
          onChange={(e) => setFiltros({ estado: e.target.value })}
          className="h-9 rounded-md border border-neutral-300 px-2 text-sm focus:border-primary-500 focus:outline-none"
        >
          <option value="">Todos los estados</option>
          <option value="PENDIENTE">Pendiente</option>
          <option value="APROBADA">Aprobada</option>
          <option value="RECHAZADA">Rechazada</option>
          <option value="APLICADA">Aplicada</option>
        </select>
        <button
          type="button"
          onClick={resetFiltros}
          className="h-9 rounded-md border border-neutral-300 px-3 text-sm text-neutral-600 hover:bg-neutral-50"
        >
          Limpiar
        </button>
      </div>

      {isLoading && <LoadingFallback text="Cargando novedades..." />}

      {isError && (
        <div className="rounded-lg border border-red-200 bg-red-50 p-4 text-sm text-red-700">
          Error al cargar novedades. Intenta nuevamente.
        </div>
      )}

      {!isLoading && !isError && data && (
        <div className="overflow-hidden rounded-lg border border-neutral-200 bg-white shadow-sm">
          <table className="w-full text-sm">
            <thead className="border-b border-neutral-200 bg-neutral-50">
              <tr>
                <th className="px-4 py-3 text-left font-medium text-neutral-600">Empleado</th>
                <th className="px-4 py-3 text-left font-medium text-neutral-600">Tipo</th>
                <th className="px-4 py-3 text-left font-medium text-neutral-600">Fecha inicio</th>
                <th className="px-4 py-3 text-left font-medium text-neutral-600">Período</th>
                <th className="px-4 py-3 text-left font-medium text-neutral-600">Estado</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-neutral-100">
              {data.results.map((novedad) => (
                <tr key={novedad.id} className="hover:bg-neutral-50">
                  <td className="px-4 py-3 font-medium text-neutral-900">
                    {novedad.empleado_nombre}
                  </td>
                  <td className="px-4 py-3 text-neutral-600">{novedad.tipo_novedad}</td>
                  <td className="px-4 py-3 text-neutral-600">
                    {formatDate(novedad.fecha_inicio)}
                  </td>
                  <td className="px-4 py-3 text-neutral-600">
                    {novedad.periodo_nombre ?? '—'}
                  </td>
                  <td className="px-4 py-3">
                    <span
                      className={`rounded-full px-2 py-0.5 text-xs font-medium ${ESTADO_COLORS[novedad.estado] ?? 'bg-neutral-100 text-neutral-600'}`}
                    >
                      {novedad.estado}
                    </span>
                  </td>
                </tr>
              ))}
              {data.results.length === 0 && (
                <tr>
                  <td colSpan={5} className="px-4 py-8 text-center text-neutral-400">
                    No hay novedades con los filtros aplicados.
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
