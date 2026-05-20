import { useEmpleados } from '../hooks/useEmpleados'
import { useFiltrosEmpleados } from '@/shared/stores/filtros-empleados-store'
import { LoadingFallback } from '@/shared/components/LoadingFallback'
import { formatDate } from '@/shared/lib/format'
import { Link } from 'react-router-dom'

export default function EmpleadosPage() {
  const { filtros, setFiltros, resetFiltros } = useFiltrosEmpleados()
  const { data, isLoading, isError } = useEmpleados(filtros)

  return (
    <div className="flex flex-col gap-6">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-xl font-semibold text-neutral-900">Empleados</h1>
          <p className="mt-1 text-sm text-neutral-500">
            {data ? `${data.count} empleados encontrados` : 'Listado de empleados'}
          </p>
        </div>
      </div>

      {/* Filtros */}
      <div className="flex flex-wrap items-center gap-3">
        <input
          type="search"
          placeholder="Buscar empleado..."
          value={filtros.search}
          onChange={(e) => setFiltros({ search: e.target.value })}
          className="h-9 w-60 rounded-md border border-neutral-300 px-3 text-sm focus:border-primary-500 focus:outline-none"
        />
        <select
          title="Estado"
          value={filtros.estado}
          onChange={(e) => setFiltros({ estado: e.target.value as 'ACTIVO' | 'INACTIVO' | '' })}
          className="h-9 rounded-md border border-neutral-300 px-2 text-sm focus:border-primary-500 focus:outline-none"
        >
          <option value="">Todos los estados</option>
          <option value="ACTIVO">Activo</option>
          <option value="INACTIVO">Inactivo</option>
        </select>
        <button
          type="button"
          onClick={resetFiltros}
          className="h-9 rounded-md border border-neutral-300 px-3 text-sm text-neutral-600 hover:bg-neutral-50"
        >
          Limpiar
        </button>
      </div>

      {isLoading && <LoadingFallback text="Cargando empleados..." />}

      {isError && (
        <div className="rounded-lg border border-red-200 bg-red-50 p-4 text-sm text-red-700">
          Error al cargar empleados. Intenta nuevamente.
        </div>
      )}

      {!isLoading && !isError && data && (
        <div className="overflow-hidden rounded-lg border border-neutral-200 bg-white shadow-sm">
          <table className="w-full text-sm">
            <thead className="border-b border-neutral-200 bg-neutral-50">
              <tr>
                <th className="px-4 py-3 text-left font-medium text-neutral-600">Empleado</th>
                <th className="px-4 py-3 text-left font-medium text-neutral-600">Identificación</th>
                <th className="px-4 py-3 text-left font-medium text-neutral-600">Cargo</th>
                <th className="px-4 py-3 text-left font-medium text-neutral-600">Ingreso</th>
                <th className="px-4 py-3 text-left font-medium text-neutral-600">Estado</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-neutral-100">
              {data.results.map((empleado) => (
                <tr key={empleado.id} className="hover:bg-neutral-50">
                  <td className="px-4 py-3">
                    <Link
                      to={`/empleados/${empleado.id}`}
                      className="font-medium text-primary-600 hover:underline"
                    >
                      {empleado.nombre_completo}
                    </Link>
                  </td>
                  <td className="px-4 py-3 text-neutral-600">
                    {empleado.tipo_identificacion}: {empleado.numero_identificacion}
                  </td>
                  <td className="px-4 py-3 text-neutral-600">
                    {empleado.cargo?.nombre ?? '—'}
                  </td>
                  <td className="px-4 py-3 text-neutral-600">
                    {formatDate(empleado.fecha_ingreso)}
                  </td>
                  <td className="px-4 py-3">
                    <span
                      className={
                        empleado.estado === 'ACTIVO'
                          ? 'rounded-full bg-green-100 px-2 py-0.5 text-xs font-medium text-green-700'
                          : 'rounded-full bg-neutral-100 px-2 py-0.5 text-xs font-medium text-neutral-500'
                      }
                    >
                      {empleado.estado}
                    </span>
                  </td>
                </tr>
              ))}
              {data.results.length === 0 && (
                <tr>
                  <td colSpan={5} className="px-4 py-8 text-center text-neutral-400">
                    No hay empleados con los filtros aplicados.
                  </td>
                </tr>
              )}
            </tbody>
          </table>

          {/* Paginación básica */}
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
