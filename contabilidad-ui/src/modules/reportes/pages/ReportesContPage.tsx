import { useQuery, useMutation } from '@tanstack/react-query'
import {
  reportesContService,
  type GenerarReporteDto,
  type TipoReporteContable,
  type FormatoReporte,
} from '../services/reportesContService'
import { reportesContQueryKeys } from '../hooks/reportesContQueryKeys'
import { useExportacion } from '../stores/exportacionStore'
import { LoadingFallback } from '@/shared/components/LoadingFallback'

const TITULOS: Record<TipoReporteContable, string> = {
  LIBRO_DIARIO:         'Libro Diario',
  LIBRO_MAYOR:          'Libro Mayor',
  BALANCE_COMPROBACION: 'Balance de Comprobación',
  ESTADO_SITUACION:     'Estado de Situación Financiera',
  ESTADO_RESULTADOS:    'Estado de Resultados',
  FLUJO_EFECTIVO:       'Estado de Flujo de Efectivo',
}

const DESCRIPCIONES: Record<TipoReporteContable, string> = {
  LIBRO_DIARIO:         'Registro cronológico de todos los asientos contables',
  LIBRO_MAYOR:          'Saldos y movimientos por cuenta contable',
  BALANCE_COMPROBACION: 'Verificación de débitos y créditos del período',
  ESTADO_SITUACION:     'Activos, pasivos y patrimonio al cierre del período',
  ESTADO_RESULTADOS:    'Ingresos y gastos del período fiscal',
  FLUJO_EFECTIVO:       'Entradas y salidas de efectivo del período',
}

const TIPOS: TipoReporteContable[] = [
  'LIBRO_DIARIO',
  'LIBRO_MAYOR',
  'BALANCE_COMPROBACION',
  'ESTADO_SITUACION',
  'ESTADO_RESULTADOS',
  'FLUJO_EFECTIVO',
]

function ExportacionStatus() {
  const { jobId, status, urlDescarga, reset } = useExportacion()

  // Poll while pending/running
  useQuery({
    queryKey: reportesContQueryKeys.job(jobId ?? ''),
    queryFn: () => reportesContService.obtenerEstadoJob(jobId ?? ''),
    enabled: Boolean(jobId) && (status === 'PENDING' || status === 'RUNNING'),
    refetchInterval: 2000,
    select: (data) => data,
  })

  if (!jobId) return null

  const statusMap: Record<string, { label: string; cls: string }> = {
    PENDING: { label: 'Preparando exportación...', cls: 'text-yellow-700 bg-yellow-50 border-yellow-200' },
    RUNNING: { label: 'Generando reporte...', cls: 'text-blue-700 bg-blue-50 border-blue-200' },
    DONE:    { label: 'Reporte listo', cls: 'text-green-700 bg-green-50 border-green-200' },
    ERROR:   { label: 'Error al generar reporte', cls: 'text-red-700 bg-red-50 border-red-200' },
  }

  const current = statusMap[status ?? 'PENDING'] ?? statusMap.PENDING

  return (
    <div className={`flex items-center justify-between rounded-md border p-3 text-sm ${current.cls}`}>
      <span>{current.label}</span>
      <div className="flex items-center gap-2">
        {status === 'DONE' && urlDescarga && (
          <a
            href={urlDescarga}
            className="rounded-md bg-green-700 px-3 py-1 text-xs text-white hover:bg-green-800"
            download
          >
            Descargar
          </a>
        )}
        <button onClick={reset} className="text-xs underline hover:no-underline">
          Cerrar
        </button>
      </div>
    </div>
  )
}

export function ReportesContPage() {
  const { setJob } = useExportacion()

  const { data, isLoading } = useQuery({
    queryKey: reportesContQueryKeys.list(),
    queryFn: () => reportesContService.listar(),
    staleTime: 5 * 60_000,
    refetchOnWindowFocus: false,
  })

  const generar = useMutation({
    mutationFn: (dto: GenerarReporteDto) => reportesContService.generar(dto),
    onSuccess: (solicitud) => {
      setJob(solicitud.job_id)
    },
  })

  const handleGenerar = (tipo: TipoReporteContable, formato: FormatoReporte) => {
    generar.mutate({ tipo, formato })
  }

  const reportes = data?.results

  return (
    <div className="space-y-4">
      <header>
        <h1 className="text-2xl font-bold text-neutral-900">Reportes Contables</h1>
        <p className="text-sm text-neutral-500">Exportación de informes en PDF y Excel</p>
      </header>

      <ExportacionStatus />

      {isLoading && <LoadingFallback text="Cargando reportes disponibles..." />}

      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
        {(reportes
          ? reportes.map((r) => ({ tipo: r.tipo, formatos: r.formatos_disponibles }))
          : TIPOS.map((tipo) => ({ tipo, formatos: ['PDF', 'XLSX'] as FormatoReporte[] }))
        ).map(({ tipo, formatos }) => (
          <div
            key={tipo}
            className="flex flex-col gap-3 rounded-lg border border-neutral-200 bg-white p-4"
          >
            <div>
              <h3 className="font-semibold text-neutral-900">{TITULOS[tipo]}</h3>
              <p className="mt-0.5 text-xs text-neutral-500">{DESCRIPCIONES[tipo]}</p>
            </div>
            <div className="mt-auto flex gap-2">
              {formatos.map((fmt) => (
                <button
                  key={fmt}
                  onClick={() => handleGenerar(tipo, fmt)}
                  disabled={generar.isPending}
                  className="flex-1 rounded-md border border-neutral-200 px-3 py-1.5 text-xs font-medium text-neutral-700 hover:bg-neutral-50 disabled:opacity-50"
                >
                  {fmt}
                </button>
              ))}
            </div>
          </div>
        ))}
      </div>
    </div>
  )
}
