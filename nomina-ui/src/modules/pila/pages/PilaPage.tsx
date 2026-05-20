import { usePila } from '../hooks/usePila'
import { LoadingFallback } from '@/shared/components/LoadingFallback'
import { formatDate, formatCOP } from '@/shared/lib/format'

const ESTADO_COLORS: Record<string, string> = {
  BORRADOR: 'bg-neutral-100 text-neutral-600',
  GENERADA: 'bg-blue-100 text-blue-700',
  TRANSMITIDA: 'bg-yellow-100 text-yellow-700',
  ACEPTADA: 'bg-green-100 text-green-700',
  RECHAZADA: 'bg-red-100 text-red-600',
}

export default function PilaPage() {
  const { data, isLoading, isError } = usePila()

  return (
    <div className="flex flex-col gap-6">
      <div>
        <h1 className="text-xl font-semibold text-neutral-900">Planilla PILA</h1>
        <p className="mt-1 text-sm text-neutral-500">
          Aportes a seguridad social (salud, pensión, ARL, caja).
        </p>
      </div>

      {isLoading && <LoadingFallback text="Cargando planillas PILA..." />}

      {isError && (
        <div className="rounded-lg border border-red-200 bg-red-50 p-4 text-sm text-red-700">
          Error al cargar planillas PILA. Intenta nuevamente.
        </div>
      )}

      {!isLoading && !isError && data && (
        <div className="overflow-hidden rounded-lg border border-neutral-200 bg-white shadow-sm">
          <table className="w-full text-sm">
            <thead className="border-b border-neutral-200 bg-neutral-50">
              <tr>
                <th className="px-4 py-3 text-left font-medium text-neutral-600">Período</th>
                <th className="px-4 py-3 text-left font-medium text-neutral-600">N° Planilla</th>
                <th className="px-4 py-3 text-left font-medium text-neutral-600">Generación</th>
                <th className="px-4 py-3 text-right font-medium text-neutral-600">Total PILA</th>
                <th className="px-4 py-3 text-left font-medium text-neutral-600">Estado</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-neutral-100">
              {data.results.map((pila) => (
                <tr key={pila.id} className="hover:bg-neutral-50">
                  <td className="px-4 py-3 text-neutral-900">{pila.periodo_nombre}</td>
                  <td className="px-4 py-3 text-neutral-600">{pila.numero_planilla ?? '—'}</td>
                  <td className="px-4 py-3 text-neutral-600">
                    {pila.fecha_generacion ? formatDate(pila.fecha_generacion) : '—'}
                  </td>
                  <td className="px-4 py-3 text-right font-medium text-neutral-900">
                    {formatCOP(pila.total_pila)}
                  </td>
                  <td className="px-4 py-3">
                    <span
                      className={`rounded-full px-2 py-0.5 text-xs font-medium ${ESTADO_COLORS[pila.estado] ?? 'bg-neutral-100 text-neutral-600'}`}
                    >
                      {pila.estado}
                    </span>
                  </td>
                </tr>
              ))}
              {data.results.length === 0 && (
                <tr>
                  <td colSpan={5} className="px-4 py-8 text-center text-neutral-400">
                    No hay planillas PILA generadas.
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
