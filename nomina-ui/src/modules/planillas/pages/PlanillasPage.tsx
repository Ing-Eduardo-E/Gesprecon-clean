import { usePlanillas } from '../hooks/usePlanillas'
import { LoadingFallback } from '@/shared/components/LoadingFallback'
import { formatDate } from '@/shared/lib/format'

export default function PlanillasPage() {
  const { data, isLoading, isError } = usePlanillas()

  return (
    <div className="flex flex-col gap-6">
      <div>
        <h1 className="text-xl font-semibold text-neutral-900">Planillas y Documentos</h1>
        <p className="mt-1 text-sm text-neutral-500">
          Dispersión bancaria, comprobantes y colillas de pago.
        </p>
      </div>

      {isLoading && <LoadingFallback text="Cargando planillas..." />}

      {isError && (
        <div className="rounded-lg border border-red-200 bg-red-50 p-4 text-sm text-red-700">
          Error al cargar planillas. Intenta nuevamente.
        </div>
      )}

      {!isLoading && !isError && data && (
        <div className="overflow-hidden rounded-lg border border-neutral-200 bg-white shadow-sm">
          <table className="w-full text-sm">
            <thead className="border-b border-neutral-200 bg-neutral-50">
              <tr>
                <th className="px-4 py-3 text-left font-medium text-neutral-600">Nombre</th>
                <th className="px-4 py-3 text-left font-medium text-neutral-600">Tipo</th>
                <th className="px-4 py-3 text-left font-medium text-neutral-600">Período</th>
                <th className="px-4 py-3 text-left font-medium text-neutral-600">Generación</th>
                <th className="px-4 py-3 text-left font-medium text-neutral-600">Archivo</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-neutral-100">
              {data.results.map((planilla) => (
                <tr key={planilla.id} className="hover:bg-neutral-50">
                  <td className="px-4 py-3 text-neutral-900">{planilla.nombre}</td>
                  <td className="px-4 py-3 text-neutral-600">{planilla.tipo}</td>
                  <td className="px-4 py-3 text-neutral-600">{planilla.periodo_nombre}</td>
                  <td className="px-4 py-3 text-neutral-600">
                    {formatDate(planilla.fecha_generacion)}
                  </td>
                  <td className="px-4 py-3">
                    {planilla.url_archivo ? (
                      <a
                        href={planilla.url_archivo}
                        target="_blank"
                        rel="noreferrer"
                        className="text-primary-600 hover:underline"
                      >
                        Descargar
                      </a>
                    ) : (
                      <span className="text-neutral-400">—</span>
                    )}
                  </td>
                </tr>
              ))}
              {data.results.length === 0 && (
                <tr>
                  <td colSpan={5} className="px-4 py-8 text-center text-neutral-400">
                    No hay planillas generadas.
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
