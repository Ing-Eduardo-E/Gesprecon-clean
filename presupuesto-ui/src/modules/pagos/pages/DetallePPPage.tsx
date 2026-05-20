import { useNavigate, useParams, Link } from 'react-router-dom'
import { ArrowLeft, CheckCircle, XCircle } from 'lucide-react'
import { useObtenerPP, usePagarPP, useAnularPP } from '../hooks/use-pps'
import { LoadingFallback } from '@/shared/components/LoadingFallback'
import { formatCOP, formatFechaLarga } from '@/shared/lib/format'
import type { EstadoPP } from '@/types'

const ESTADO_LABELS: Record<EstadoPP, string> = {
  BORRADOR: 'Borrador',
  PAGADA: 'Pagada',
  ANULADA: 'Anulada',
}

export function DetallePPPage() {
  const { id } = useParams<{ id: string }>()
  const navigate = useNavigate()
  const { data: pp, isLoading, isError } = useObtenerPP(id!)
  const pagar = usePagarPP()
  const anular = useAnularPP()

  if (isLoading) return <LoadingFallback text="Cargando PP…" />
  if (isError || !pp)
    return (
      <div className="rounded-lg border border-red-200 bg-red-50 p-6 text-sm text-red-600">
        No se pudo cargar el pago.{' '}
        <Link to="/pagos" className="underline">
          Volver
        </Link>
      </div>
    )

  const esBorrador = pp.estado === 'BORRADOR'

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
              <button
                onClick={() => pagar.mutate(pp.id)}
                disabled={pagar.isPending}
                className="inline-flex items-center gap-2 rounded-md bg-green-600 px-3 py-1.5 text-sm font-medium text-white hover:bg-green-700 disabled:opacity-50"
              >
                <CheckCircle className="h-4 w-4" />
                Pagar
              </button>
              <button
                onClick={() => {
                  const motivo = prompt('Motivo de anulación:')
                  if (motivo) anular.mutate({ id: pp.id, dto: { motivo } })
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
            <h1 className="font-mono text-2xl font-bold text-neutral-900">{pp.numero_pp}</h1>
            <p className="mt-1 text-sm text-neutral-500">
              Fecha de pago: {formatFechaLarga(pp.fecha_pago)} · Vigencia {pp.vigencia_anio}
            </p>
          </div>
          <span className="rounded-full bg-neutral-100 px-3 py-1 text-sm font-medium text-neutral-700">
            {ESTADO_LABELS[pp.estado]}
          </span>
        </div>

        <dl className="mt-6 grid grid-cols-2 gap-4 text-sm sm:grid-cols-3">
          <div>
            <dt className="text-neutral-500">Beneficiario</dt>
            <dd className="font-medium text-neutral-900">{pp.beneficiario?.nombre ?? '—'}</dd>
          </div>
          <div>
            <dt className="text-neutral-500">OP vinculada</dt>
            <dd className="font-medium text-neutral-900">
              <Link
                to={`/obligaciones/${pp.op.id}`}
                className="font-mono text-primary-600 hover:underline"
              >
                {pp.op.numero_op}
              </Link>
            </dd>
          </div>
          <div>
            <dt className="text-neutral-500">Valor total</dt>
            <dd className="font-semibold text-neutral-900">{formatCOP(pp.valor_total)}</dd>
          </div>
          {pp.banco && (
            <div>
              <dt className="text-neutral-500">Banco</dt>
              <dd className="font-medium text-neutral-900">{pp.banco}</dd>
            </div>
          )}
          {pp.cuenta && (
            <div>
              <dt className="text-neutral-500">Cuenta</dt>
              <dd className="font-medium text-neutral-900">{pp.cuenta}</dd>
            </div>
          )}
          {pp.forma_pago && (
            <div>
              <dt className="text-neutral-500">Forma de pago</dt>
              <dd className="font-medium text-neutral-900">{pp.forma_pago}</dd>
            </div>
          )}
        </dl>

        {pp.observaciones && (
          <div className="mt-4 rounded-md bg-neutral-50 px-4 py-3 text-sm text-neutral-700">
            {pp.observaciones}
          </div>
        )}

        {pp.motivo_anulacion && (
          <div className="mt-4 rounded-md bg-red-50 px-4 py-3 text-sm text-red-700">
            <span className="font-medium">Motivo de anulación:</span> {pp.motivo_anulacion}
          </div>
        )}
      </div>
    </div>
  )
}
