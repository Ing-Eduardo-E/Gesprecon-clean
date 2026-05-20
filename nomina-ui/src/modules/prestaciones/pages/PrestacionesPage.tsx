import { usePrestaciones } from '../hooks/usePrestaciones'
import { LoadingFallback } from '@/shared/components/LoadingFallback'
import { formatDate, formatCOP } from '@/shared/lib/format'

export default function PrestacionesPage() {
  const { data, isLoading, isError } = usePrestaciones()

  return (
    <div className="flex flex-col gap-6">
      <div>
        <h1 className="text-xl font-semibold text-neutral-900">Prestaciones Sociales</h1>
        <p className="mt-1 text-sm text-neutral-500">
          Prima, cesantías, intereses y vacaciones.
        </p>
      </div>

      {isLoading && <LoadingFallback text="Cargando prestaciones..." />}

      {isError && (
        <div className="rounded-lg border border-red-200 bg-red-50 p-4 text-sm text-red-700">
          Error al cargar prestaciones. Intenta nuevamente.
        </div>
      )}

      {!isLoading && !isError && data && (
        <div className="overflow-hidden rounded-lg border border-neutral-200 bg-white shadow-sm">
          <table className="w-full text-sm">
            <thead className="border-b border-neutral-200 bg-neutral-50">
              <tr>
                <th className="px-4 py-3 text-left font-medium text-neutral-600">Empleado</th>
                <th className="px-4 py-3 text-left font-medium text-neutral-600">Tipo</th>
                <th className="px-4 py-3 text-left font-medium text-neutral-600">Período</th>
                <th className="px-4 py-3 text-right font-medium text-neutral-600">Valor</th>
                <th className="px-4 py-3 text-left font-medium text-neutral-600">Estado</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-neutral-100">
              {data.results.map((prestacion) => (
                <tr key={prestacion.id} className="hover:bg-neutral-50">
                  <td className="px-4 py-3 text-neutral-900">{prestacion.empleado_nombre}</td>
                  <td className="px-4 py-3 text-neutral-600">{prestacion.tipo}</td>
                  <td className="px-4 py-3 text-neutral-600">
                    {formatDate(prestacion.fecha_inicio)} – {formatDate(prestacion.fecha_fin)}
                  </td>
                  <td className="px-4 py-3 text-right font-medium text-neutral-900">
                    {formatCOP(prestacion.valor)}
                  </td>
                  <td className="px-4 py-3">
                    <span className="rounded-full bg-neutral-100 px-2 py-0.5 text-xs font-medium text-neutral-600">
                      {prestacion.estado}
                    </span>
                  </td>
                </tr>
              ))}
              {data.results.length === 0 && (
                <tr>
                  <td colSpan={5} className="px-4 py-8 text-center text-neutral-400">
                    No hay prestaciones registradas.
                  </td>
                </tr>
              )}
            </tbody>
          </table>
        </div>
      )}
    </div>
  )
}
