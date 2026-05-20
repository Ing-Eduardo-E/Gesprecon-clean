import { useParams, useNavigate } from 'react-router-dom'
import { ArrowLeft, Download, RefreshCw, XCircle } from 'lucide-react'
import { useObtenerEnvio } from '../hooks/useNominaElectronica'
import { useReintentarEnvio, useAnularEnvio } from '../hooks/useReintentar'
import { LoadingFallback } from '@/shared/components/LoadingFallback'
import { useAuth } from '@/shared/stores/auth-store'
import { cn } from '@/shared/lib/cn'
import type { EstadoDian } from '@/types'

const ESTADO_COLORS: Record<EstadoDian, string> = {
  PENDIENTE:      'bg-neutral-100 text-neutral-700',
  ENVIANDO:       'bg-blue-100 text-blue-700',
  EN_VALIDACION:  'bg-yellow-100 text-yellow-700',
  ACEPTADO:       'bg-green-100 text-green-700',
  RECHAZADO:      'bg-red-100 text-red-700',
  ANULADO:        'bg-neutral-200 text-neutral-500',
}

export default function DetalleNominaPage() {
  const { id } = useParams<{ id: string }>()
  const navigate = useNavigate()
  const { hasPermiso } = useAuth()

  const { data: envio, isLoading, isError } = useObtenerEnvio(id ?? '')
  const reintentar = useReintentarEnvio()
  const anular = useAnularEnvio()

  if (isLoading) return <LoadingFallback text="Cargando envío..." />

  if (isError || !envio) {
    return (
      <div className="rounded border border-red-200 bg-red-50 p-6 text-sm text-red-700">
        No se pudo cargar el envío de nómina.
      </div>
    )
  }

  const puedeReintentar =
    hasPermiso('dian.envios.reintentar') &&
    (envio.estado === 'RECHAZADO' || envio.estado === 'PENDIENTE')

  const puedeAnular =
    hasPermiso('dian.envios.anular') &&
    envio.estado !== 'ANULADO' &&
    envio.estado !== 'ACEPTADO'

  return (
    <div className="space-y-6">
      <div className="flex items-center gap-3">
        <button
          type="button"
          onClick={() => navigate(-1)}
          className="flex items-center gap-1 text-sm text-neutral-500 hover:text-neutral-800"
        >
          <ArrowLeft className="h-4 w-4" />
          Volver
        </button>
        <h2 className="text-xl font-semibold text-neutral-900">
          Envío nómina — {envio.numero_nomina}
        </h2>
        <span className={cn('rounded px-2 py-0.5 text-xs font-medium', ESTADO_COLORS[envio.estado])}>
          {envio.estado}
        </span>
      </div>

      <div className="grid grid-cols-1 gap-4 md:grid-cols-2">
        <div className="space-y-3 rounded-lg border border-neutral-200 bg-white p-4">
          <h3 className="text-sm font-semibold text-neutral-700">Información del envío</h3>
          <dl className="space-y-2 text-sm">
            <div className="flex justify-between">
              <dt className="text-neutral-500">Empleado</dt>
              <dd className="font-medium">{envio.empleado_nombre}</dd>
            </div>
            <div className="flex justify-between">
              <dt className="text-neutral-500">Documento</dt>
              <dd>{envio.empleado_documento}</dd>
            </div>
            <div className="flex justify-between">
              <dt className="text-neutral-500">Período</dt>
              <dd>{envio.periodo}</dd>
            </div>
            <div className="flex justify-between">
              <dt className="text-neutral-500">Intentos</dt>
              <dd>{envio.intentos}</dd>
            </div>
            <div className="flex justify-between">
              <dt className="text-neutral-500">Fecha envío</dt>
              <dd>
                {envio.fecha_envio
                  ? new Date(envio.fecha_envio).toLocaleString('es-CO')
                  : '—'}
              </dd>
            </div>
          </dl>
        </div>

        <div className="space-y-3 rounded-lg border border-neutral-200 bg-white p-4">
          <h3 className="text-sm font-semibold text-neutral-700">DIAN</h3>
          <dl className="space-y-2 text-sm">
            <div className="flex justify-between">
              <dt className="text-neutral-500">CUFE</dt>
              <dd className="font-mono text-xs break-all">{envio.codigo_cufe ?? '—'}</dd>
            </div>
          </dl>

          {envio.descripcion_error && (
            <div className="rounded bg-red-50 p-3 text-xs text-red-700">
              <strong>Error:</strong> {envio.descripcion_error}
            </div>
          )}
        </div>
      </div>

      {/* Acciones */}
      <div className="flex flex-wrap gap-3">
        {envio.xml_url && (
          <a
            href={envio.xml_url}
            target="_blank"
            rel="noreferrer"
            className="flex items-center gap-2 rounded-md bg-neutral-100 px-4 py-2 text-sm font-medium text-neutral-700 hover:bg-neutral-200"
          >
            <Download className="h-4 w-4" />
            Descargar XML
          </a>
        )}

        {puedeReintentar && (
          <button
            type="button"
            disabled={reintentar.isPending}
            onClick={() => reintentar.mutate(envio.id)}
            className="flex items-center gap-2 rounded-md bg-primary-600 px-4 py-2 text-sm font-medium text-white hover:bg-primary-700 disabled:opacity-50"
          >
            <RefreshCw className={cn('h-4 w-4', reintentar.isPending && 'animate-spin')} />
            {reintentar.isPending ? 'Reintentando...' : 'Reintentar'}
          </button>
        )}

        {puedeAnular && (
          <button
            type="button"
            disabled={anular.isPending}
            onClick={() => anular.mutate(envio.id)}
            className="flex items-center gap-2 rounded-md border border-red-200 px-4 py-2 text-sm font-medium text-red-600 hover:bg-red-50 disabled:opacity-50"
          >
            <XCircle className="h-4 w-4" />
            {anular.isPending ? 'Anulando...' : 'Anular'}
          </button>
        )}
      </div>

      {(reintentar.isError || anular.isError) && (
        <div className="rounded border border-red-200 bg-red-50 p-3 text-sm text-red-700">
          {reintentar.error?.detail ?? anular.error?.detail ?? 'Error en la operación'}
        </div>
      )}
    </div>
  )
}
