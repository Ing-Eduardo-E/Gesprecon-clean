import { useRetroactivos } from '../hooks/useRetroactivos'
import { LoadingFallback } from '@/shared/components/LoadingFallback'
import { formatDate, formatCOP } from '@/shared/lib/format'

const ESTADO_COLORS: Record<string, string> = {
  PENDIENTE: 'bg-yellow-100 text-yellow-700',
  CALCULADO: 'bg-blue-100 text-blue-700',
  APROBADO: 'bg-green-100 text-green-700',
  PAGADO: 'bg-emerald-100 text-emerald-700',
  ANULADO: 'bg-red-100 text-red-600',
}

export default function RetroactivosPage() {
  const { data, isLoading, isError } = useRetroactivos()

  return (
    <div className="flex flex-col gap-6">
      <div>
        <h1 className="text-xl font-semibold text-neutral-900">Retroactivos</h1>
        <p className="mt-1 text-sm text-neutral-500">
          Diferencias salariales de períodos anteriores.
        </p>
      </div>

      {isLoading && <LoadingFallback text="Cargando retroactivos..." />}

      {isError && (
        <div className="rounded-lg border border-red-200 bg-red-50 p-4 text-sm text-red-700">
          Error al cargar retroactivos. Intenta nuevamente.
        </div>
      )}

      {!isLoading && !isError && data && (
        <div className="overflow-hidden rounded-lg border border-neutral-200 bg-white shadow-sm">
          <table className="w-full text-sm">
            <thead className="border-b border-neutral-200 bg-neutral-50">
              <tr>
                <th className="px-4 py-3 text-left font-medium text-neutral-600">Empleado</th>
                <th className="px-4 py-3 text-left font-medium text-neutral-600">Descripción</th>
                <th className="px-4 py-3 text-left font-medium text-neutral-600">Período afectado</th>
                <th className="px-4 py-3 text-right font-medium text-neutral-600">Diferencia</th>
                <th className="px-4 py-3 text-left font-medium text-neutral-600">Estado</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-neutral-100">
              {data.results.map((retroactivo) => (
                <tr key={retroactivo.id} className="hover:bg-neutral-50">
                  <td className="px-4 py-3 text-neutral-900">{retroactivo.empleado_nombre}</td>
                  <td className="px-4 py-3 text-neutral-600">{retroactivo.descripcion}</td>
                  <td className="px-4 py-3 text-neutral-600">
                    {formatDate(retroactivo.fecha_inicio_afectado)} –{' '}
                    {formatDate(retroactivo.fecha_fin_afectado)}
                  </td>
                  <td className="px-4 py-3 text-right font-medium text-neutral-900">
                    {formatCOP(retroactivo.total_diferencia)}
                  </td>
                  <td className="px-4 py-3">
                    <span
                      className={`rounded-full px-2 py-0.5 text-xs font-medium ${ESTADO_COLORS[retroactivo.estado] ?? 'bg-neutral-100 text-neutral-600'}`}
                    >
                      {retroactivo.estado}
                    </span>
                  </td>
                </tr>
              ))}
              {data.results.length === 0 && (
                <tr>
                  <td colSpan={5} className="px-4 py-8 text-center text-neutral-400">
                    No hay retroactivos registrados.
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
