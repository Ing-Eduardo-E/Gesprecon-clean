import { useMutation, useQueryClient } from '@tanstack/react-query'
import { useReportes } from '../hooks/useReportes'
import { reportesService } from '../services/reportesService'
import { reportesQueryKeys } from '../hooks/reportesQueryKeys'
import { LoadingFallback } from '@/shared/components/LoadingFallback'
import { formatDate } from '@/shared/lib/format'
import type {
  TipoReporte,
  FormatoReporte,
  GenerarReporteParams,
} from '../services/reportesService'

const TIPO_LABELS: Record<TipoReporte, string> = {
  NOMINA_PERIODO: 'Nómina del período',
  COLILLAS_PAGO: 'Colillas de pago',
  CERTIFICADO_INGRESOS: 'Certificado de ingresos',
  RESUMEN_APORTES: 'Resumen aportes',
  LIBRO_NOMINA: 'Libro de nómina',
  VACACIONES: 'Vacaciones',
  CESANTIAS: 'Cesantías',
}

const REPORTES_DISPONIBLES: { tipo: TipoReporte; formatos: FormatoReporte[] }[] = [
  { tipo: 'NOMINA_PERIODO', formatos: ['PDF', 'XLSX'] },
  { tipo: 'COLILLAS_PAGO', formatos: ['PDF'] },
  { tipo: 'CERTIFICADO_INGRESOS', formatos: ['PDF'] },
  { tipo: 'RESUMEN_APORTES', formatos: ['PDF', 'XLSX', 'CSV'] },
  { tipo: 'LIBRO_NOMINA', formatos: ['XLSX'] },
  { tipo: 'VACACIONES', formatos: ['XLSX'] },
  { tipo: 'CESANTIAS', formatos: ['XLSX'] },
]

export default function ReportesPage() {
  const queryClient = useQueryClient()
  const { data, isLoading, isError } = useReportes()

  const { mutate, isPending } = useMutation({
    mutationFn: (params: GenerarReporteParams) => reportesService.generar(params),
    onSuccess: () => {
      void queryClient.invalidateQueries({ queryKey: reportesQueryKeys.all })
    },
  })

  function handleGenerar(tipo: TipoReporte, formato: FormatoReporte) {
    mutate({ tipo, formato })
  }

  return (
    <div className="flex flex-col gap-6">
      <div>
        <h1 className="text-xl font-semibold text-neutral-900">Reportes de Nómina</h1>
        <p className="mt-1 text-sm text-neutral-500">
          Genera y descarga reportes de nómina en diferentes formatos.
        </p>
      </div>

      {/* Catálogo de reportes */}
      <div className="rounded-lg border border-neutral-200 bg-white p-5 shadow-sm">
        <h2 className="mb-4 text-sm font-semibold uppercase tracking-wide text-neutral-500">
          Generar reporte
        </h2>
        <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
          {REPORTES_DISPONIBLES.map(({ tipo, formatos }) => (
            <div
              key={tipo}
              className="flex flex-col gap-2 rounded-lg border border-neutral-100 bg-neutral-50 p-4"
            >
              <p className="text-sm font-medium text-neutral-800">{TIPO_LABELS[tipo]}</p>
              <div className="flex flex-wrap gap-2">
                {formatos.map((fmt) => (
                  <button
                    key={fmt}
                    onClick={() => handleGenerar(tipo, fmt)}
                    disabled={isPending}
                    className="rounded border border-primary-200 px-2 py-1 text-xs font-medium text-primary-700 hover:bg-primary-50 disabled:opacity-50"
                  >
                    {fmt}
                  </button>
                ))}
              </div>
            </div>
          ))}
        </div>
      </div>

      {/* Historial */}
      <div>
        <h2 className="mb-3 text-sm font-semibold uppercase tracking-wide text-neutral-500">
          Historial
        </h2>

        {isLoading && <LoadingFallback text="Cargando historial..." />}

        {isError && (
          <div className="rounded-lg border border-red-200 bg-red-50 p-4 text-sm text-red-700">
            Error al cargar historial. Intenta nuevamente.
          </div>
        )}

        {!isLoading && !isError && data && (
          <div className="overflow-hidden rounded-lg border border-neutral-200 bg-white shadow-sm">
            <table className="w-full text-sm">
              <thead className="border-b border-neutral-200 bg-neutral-50">
                <tr>
                  <th className="px-4 py-3 text-left font-medium text-neutral-600">Nombre</th>
                  <th className="px-4 py-3 text-left font-medium text-neutral-600">Tipo</th>
                  <th className="px-4 py-3 text-left font-medium text-neutral-600">Formato</th>
                  <th className="px-4 py-3 text-left font-medium text-neutral-600">Generado</th>
                  <th className="px-4 py-3 text-left font-medium text-neutral-600">Acción</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-neutral-100">
                {data.map((reporte) => (
                  <tr key={reporte.id} className="hover:bg-neutral-50">
                    <td className="px-4 py-3 text-neutral-900">{reporte.nombre}</td>
                    <td className="px-4 py-3 text-neutral-600">
                      {TIPO_LABELS[reporte.tipo] ?? reporte.tipo}
                    </td>
                    <td className="px-4 py-3">
                      <span className="rounded bg-neutral-100 px-2 py-0.5 text-xs font-mono text-neutral-600">
                        {reporte.formato}
                      </span>
                    </td>
                    <td className="px-4 py-3 text-neutral-600">
                      {formatDate(reporte.fecha_generacion)}
                    </td>
                    <td className="px-4 py-3">
                      {reporte.estado === 'LISTO' && reporte.url_descarga ? (
                        <a
                          href={reporte.url_descarga}
                          target="_blank"
                          rel="noreferrer"
                          className="text-primary-600 hover:underline"
                        >
                          Descargar
                        </a>
                      ) : reporte.estado === 'GENERANDO' ? (
                        <span className="text-yellow-600">Generando…</span>
                      ) : (
                        <span className="text-red-500">Error</span>
                      )}
                    </td>
                  </tr>
                ))}
                {data.length === 0 && (
                  <tr>
                    <td colSpan={5} className="px-4 py-8 text-center text-neutral-400">
                      No hay reportes generados.
                    </td>
                  </tr>
                )}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </div>
  )
}
