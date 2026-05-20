import { useNavigate, useParams, Link } from 'react-router-dom'
import { ArrowLeft, CheckCircle, XCircle, Pencil } from 'lucide-react'
import { useObtenerRP, useExpedirRP, useAnularRP } from '../hooks/use-rps'
import { LoadingFallback } from '@/shared/components/LoadingFallback'
import { formatCOP, formatFechaLarga } from '@/shared/lib/format'
import type { EstadoRP } from '@/types'

const ESTADO_LABELS: Record<EstadoRP, string> = {
  BORRADOR: 'Borrador',
  EXPEDIDO: 'Expedido',
  EJECUTADO: 'Ejecutado',
  ANULADO: 'Anulado',
}

export function DetalleRPPage() {
  const { id } = useParams<{ id: string }>()
  const navigate = useNavigate()
  const { data: rp, isLoading, isError } = useObtenerRP(id!)
  const expedir = useExpedirRP()
  const anular = useAnularRP()

  if (isLoading) return <LoadingFallback text="Cargando RP…" />
  if (isError || !rp)
    return (
      <div className="rounded-lg border border-red-200 bg-red-50 p-6 text-sm text-red-600">
        No se pudo cargar el RP.{' '}
        <Link to="/registros" className="underline">
          Volver
        </Link>
      </div>
    )

  const esBorrador = rp.estado === 'BORRADOR'

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <button
          onClick={() => navigate(-1)}
          className="inline-flex items-center gap-1 text-sm text-neutral-500 hover:text-neutral-900"
        >
          <ArrowLeft className="h-4 w-4" />
          Volver
        </button>
        <div className="flex gap-2">
          {esBorrador && (
            <>
              <Link
                to={`/registros/${rp.id}/editar`}
                className="inline-flex items-center gap-2 rounded-md border border-neutral-300 px-3 py-1.5 text-sm hover:bg-neutral-50"
              >
                <Pencil className="h-4 w-4" />
                Editar
              </Link>
              <button
                onClick={() => expedir.mutate(rp.id)}
                disabled={expedir.isPending}
                className="inline-flex items-center gap-2 rounded-md bg-blue-600 px-3 py-1.5 text-sm font-medium text-white hover:bg-blue-700 disabled:opacity-50"
              >
                <CheckCircle className="h-4 w-4" />
                Expedir
              </button>
              <button
                onClick={() => {
                  const motivo = prompt('Motivo de anulación:')
                  if (motivo) anular.mutate({ id: rp.id, dto: { motivo } })
                }}
                disabled={anular.isPending}
                className="inline-flex items-center gap-2 rounded-md bg-red-600 px-3 py-1.5 text-sm font-medium text-white hover:bg-red-700 disabled:opacity-50"
              >
                <XCircle className="h-4 w-4" />
                Anular
              </button>
            </>
          )}
        </div>
      </div>

      <div className="rounded-lg border border-neutral-200 bg-white p-6">
        <div className="flex items-start justify-between">
          <div>
            <h1 className="font-mono text-2xl font-bold text-neutral-900">{rp.numero_rp}</h1>
            <p className="mt-1 text-sm text-neutral-500">
              Expedido el {formatFechaLarga(rp.fecha_expedicion)} · Vigencia {rp.vigencia_anio}
            </p>
          </div>
          <span className="rounded-full bg-neutral-100 px-3 py-1 text-sm font-medium text-neutral-700">
            {ESTADO_LABELS[rp.estado]}
          </span>
        </div>

        <dl className="mt-6 grid grid-cols-2 gap-4 text-sm sm:grid-cols-3">
          <div>
            <dt className="text-neutral-500">Beneficiario</dt>
            <dd className="font-medium text-neutral-900">{rp.beneficiario?.nombre ?? '—'}</dd>
          </div>
          <div>
            <dt className="text-neutral-500">Objeto contrato</dt>
            <dd className="font-medium text-neutral-900">{rp.objeto_contrato ?? '—'}</dd>
          </div>
          <div>
            <dt className="text-neutral-500">Valor total</dt>
            <dd className="font-semibold text-neutral-900">{formatCOP(rp.valor_total)}</dd>
          </div>
          <div>
            <dt className="text-neutral-500">Ejecutado</dt>
            <dd className="font-medium text-neutral-900">{formatCOP(rp.valor_ejecutado)}</dd>
          </div>
          <div>
            <dt className="text-neutral-500">Disponible</dt>
            <dd className="font-medium text-neutral-900">{formatCOP(rp.valor_disponible)}</dd>
          </div>
        </dl>
      </div>

      <div className="rounded-lg border border-neutral-200 bg-white">
        <div className="border-b border-neutral-200 px-6 py-4">
          <h2 className="text-sm font-semibold text-neutral-900">CDPs vinculados / Rubros</h2>
        </div>
        <table className="min-w-full text-sm">
          <thead className="bg-neutral-50">
            <tr>
              {['CDP', 'Rubro', 'Valor RP'].map((h) => (
                <th
                  key={h}
                  className="px-4 py-3 text-left text-xs font-semibold uppercase tracking-wide text-neutral-500"
                >
                  {h}
                </th>
              ))}
            </tr>
          </thead>
          <tbody className="divide-y divide-neutral-100">
            {rp.detalles.map((d) => (
              <tr key={d.id}>
                <td className="px-4 py-3 font-mono text-primary-600">
                  <Link to={`/disponibilidades/${d.cdp_id}`} className="hover:underline">
                    {d.cdp_numero}
                  </Link>
                </td>
                <td className="px-4 py-3 text-neutral-700">
                  <span className="font-mono text-xs">{d.rubro.codigo}</span> — {d.rubro.nombre}
                </td>
                <td className="px-4 py-3 font-medium">{formatCOP(d.valor)}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  )
}
