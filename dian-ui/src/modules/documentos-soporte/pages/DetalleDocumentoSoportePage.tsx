import { useParams, useNavigate } from 'react-router-dom'
import { ArrowLeft, Download, Send, RefreshCw } from 'lucide-react'
import { useObtenerDocumento } from '../hooks/useDocumentosSoporte'
import { useEnviarDocumento, useReintentarDocumento } from '../hooks/useEnviarDocumento'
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

export default function DetalleDocumentoSoportePage() {
  const { id } = useParams<{ id: string }>()
  const navigate = useNavigate()
  const { hasPermiso } = useAuth()

  const { data: doc, isLoading, isError } = useObtenerDocumento(id ?? '')
  const enviar = useEnviarDocumento()
  const reintentar = useReintentarDocumento()

  if (isLoading) return <LoadingFallback text="Cargando documento..." />

  if (isError || !doc) {
    return (
      <div className="rounded border border-red-200 bg-red-50 p-6 text-sm text-red-700">
        No se pudo cargar el documento soporte.
      </div>
    )
  }

  const puedeEnviar =
    hasPermiso('dian.ver') && doc.estado === 'PENDIENTE'

  const puedeReintentar =
    hasPermiso('dian.envios.reintentar') && doc.estado === 'RECHAZADO'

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
          Documento soporte — {doc.numero_documento}
        </h2>
        <span className={cn('rounded px-2 py-0.5 text-xs font-medium', ESTADO_COLORS[doc.estado])}>
          {doc.estado}
        </span>
      </div>

      <div className="grid grid-cols-1 gap-4 md:grid-cols-2">
        <div className="space-y-3 rounded-lg border border-neutral-200 bg-white p-4">
          <h3 className="text-sm font-semibold text-neutral-700">Información del documento</h3>
          <dl className="space-y-2 text-sm">
            <div className="flex justify-between">
              <dt className="text-neutral-500">Proveedor</dt>
              <dd className="font-medium">{doc.proveedor_nombre}</dd>
            </div>
            <div className="flex justify-between">
              <dt className="text-neutral-500">NIT</dt>
              <dd>{doc.proveedor_nit}</dd>
            </div>
            <div className="flex justify-between">
              <dt className="text-neutral-500">Fecha</dt>
              <dd>{new Date(doc.fecha_documento).toLocaleDateString('es-CO')}</dd>
            </div>
            <div className="flex justify-between">
              <dt className="text-neutral-500">Valor total</dt>
              <dd className="font-semibold">
                {Number(doc.valor_total).toLocaleString('es-CO', {
                  style: 'currency',
                  currency: 'COP',
                  maximumFractionDigits: 0,
                })}
              </dd>
            </div>
            <div className="flex justify-between">
              <dt className="text-neutral-500">Intentos</dt>
              <dd>{doc.intentos}</dd>
            </div>
          </dl>
        </div>

        <div className="space-y-3 rounded-lg border border-neutral-200 bg-white p-4">
          <h3 className="text-sm font-semibold text-neutral-700">DIAN</h3>
          <dl className="text-sm">
            <div className="flex justify-between">
              <dt className="text-neutral-500">CUDS</dt>
              <dd className="font-mono text-xs break-all">{doc.codigo_cuds ?? '—'}</dd>
            </div>
          </dl>
          {doc.descripcion_error && (
            <div className="rounded bg-red-50 p-3 text-xs text-red-700">
              <strong>Error:</strong> {doc.descripcion_error}
            </div>
          )}
        </div>
      </div>

      <div className="flex flex-wrap gap-3">
        {doc.xml_url && (
          <a
            href={doc.xml_url}
            target="_blank"
            rel="noreferrer"
            className="flex items-center gap-2 rounded-md bg-neutral-100 px-4 py-2 text-sm font-medium text-neutral-700 hover:bg-neutral-200"
          >
            <Download className="h-4 w-4" />
            Descargar XML
          </a>
        )}

        {puedeEnviar && (
          <button
            type="button"
            disabled={enviar.isPending}
            onClick={() => enviar.mutate(doc.id)}
            className="flex items-center gap-2 rounded-md bg-primary-600 px-4 py-2 text-sm font-medium text-white hover:bg-primary-700 disabled:opacity-50"
          >
            <Send className="h-4 w-4" />
            {enviar.isPending ? 'Enviando...' : 'Enviar a DIAN'}
          </button>
        )}

        {puedeReintentar && (
          <button
            type="button"
            disabled={reintentar.isPending}
            onClick={() => reintentar.mutate(doc.id)}
            className="flex items-center gap-2 rounded-md border border-amber-200 px-4 py-2 text-sm font-medium text-amber-700 hover:bg-amber-50 disabled:opacity-50"
          >
            <RefreshCw className={cn('h-4 w-4', reintentar.isPending && 'animate-spin')} />
            {reintentar.isPending ? 'Reintentando...' : 'Reintentar envío'}
          </button>
        )}
      </div>

      {(enviar.isError || reintentar.isError) && (
        <div className="rounded border border-red-200 bg-red-50 p-3 text-sm text-red-700">
          {enviar.error?.detail ?? reintentar.error?.detail ?? 'Error en la operación'}
        </div>
      )}
    </div>
  )
}
