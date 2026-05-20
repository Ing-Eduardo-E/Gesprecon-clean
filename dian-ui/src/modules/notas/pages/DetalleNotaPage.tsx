import { useParams, useNavigate } from 'react-router-dom'
import { ArrowLeft, Download, Send, RefreshCw } from 'lucide-react'
import { useObtenerNota } from '../hooks/useNotas'
import { useEnviarNota, useReintentarNota } from '../hooks/useEnviarNota'
import { LoadingFallback } from '@/shared/components/LoadingFallback'
import { useAuth } from '@/shared/stores/auth-store'
import { cn } from '@/shared/lib/cn'
import type { EstadoDian, TipoNota } from '@/types'

const ESTADO_COLORS: Record<EstadoDian, string> = {
  PENDIENTE:      'bg-neutral-100 text-neutral-700',
  ENVIANDO:       'bg-blue-100 text-blue-700',
  EN_VALIDACION:  'bg-yellow-100 text-yellow-700',
  ACEPTADO:       'bg-green-100 text-green-700',
  RECHAZADO:      'bg-red-100 text-red-700',
  ANULADO:        'bg-neutral-200 text-neutral-500',
}

const TIPO_LABELS: Record<TipoNota, string> = {
  CREDITO: 'Nota crédito',
  DEBITO:  'Nota débito',
}

export default function DetalleNotaPage() {
  const { id } = useParams<{ id: string }>()
  const navigate = useNavigate()
  const { hasPermiso } = useAuth()

  const { data: nota, isLoading, isError } = useObtenerNota(id ?? '')
  const enviar = useEnviarNota()
  const reintentar = useReintentarNota()

  if (isLoading) return <LoadingFallback text="Cargando nota..." />

  if (isError || !nota) {
    return (
      <div className="rounded border border-red-200 bg-red-50 p-6 text-sm text-red-700">
        No se pudo cargar la nota.
      </div>
    )
  }

  const puedeEnviar = hasPermiso('dian.ver') && nota.estado === 'PENDIENTE'
  const puedeReintentar =
    hasPermiso('dian.envios.reintentar') && nota.estado === 'RECHAZADO'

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
          {TIPO_LABELS[nota.tipo]} — {nota.numero_nota}
        </h2>
        <span className={cn('rounded px-2 py-0.5 text-xs font-medium', ESTADO_COLORS[nota.estado])}>
          {nota.estado}
        </span>
      </div>

      <div className="grid grid-cols-1 gap-4 md:grid-cols-2">
        <div className="space-y-3 rounded-lg border border-neutral-200 bg-white p-4">
          <h3 className="text-sm font-semibold text-neutral-700">Información</h3>
          <dl className="space-y-2 text-sm">
            <div className="flex justify-between">
              <dt className="text-neutral-500">Tipo</dt>
              <dd>
                <span className={cn(
                  'rounded px-2 py-0.5 text-xs font-medium',
                  nota.tipo === 'CREDITO' ? 'bg-green-50 text-green-700' : 'bg-amber-50 text-amber-700',
                )}>
                  {TIPO_LABELS[nota.tipo]}
                </span>
              </dd>
            </div>
            <div className="flex justify-between">
              <dt className="text-neutral-500">Doc. origen</dt>
              <dd className="font-mono text-xs">{nota.documento_origen_numero}</dd>
            </div>
            <div className="flex justify-between">
              <dt className="text-neutral-500">Valor</dt>
              <dd className="font-semibold">
                {Number(nota.valor).toLocaleString('es-CO', {
                  style: 'currency',
                  currency: 'COP',
                  maximumFractionDigits: 0,
                })}
              </dd>
            </div>
            <div className="flex justify-between">
              <dt className="text-neutral-500">Intentos</dt>
              <dd>{nota.intentos}</dd>
            </div>
          </dl>
        </div>

        <div className="space-y-3 rounded-lg border border-neutral-200 bg-white p-4">
          <h3 className="text-sm font-semibold text-neutral-700">Motivo</h3>
          <p className="text-sm text-neutral-700">{nota.motivo}</p>

          {nota.codigo_cude && (
            <div>
              <p className="text-xs font-medium text-neutral-500">CUDE</p>
              <p className="font-mono text-xs break-all text-neutral-700">{nota.codigo_cude}</p>
            </div>
          )}

          {nota.descripcion_error && (
            <div className="rounded bg-red-50 p-3 text-xs text-red-700">
              <strong>Error:</strong> {nota.descripcion_error}
            </div>
          )}
        </div>
      </div>

      <div className="flex flex-wrap gap-3">
        {nota.xml_url && (
          <a
            href={nota.xml_url}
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
            onClick={() => enviar.mutate(nota.id)}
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
            onClick={() => reintentar.mutate(nota.id)}
            className="flex items-center gap-2 rounded-md border border-amber-200 px-4 py-2 text-sm font-medium text-amber-700 hover:bg-amber-50 disabled:opacity-50"
          >
            <RefreshCw className={cn('h-4 w-4', reintentar.isPending && 'animate-spin')} />
            {reintentar.isPending ? 'Reintentando...' : 'Reintentar'}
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
