import { useNavigate, useParams, Link } from 'react-router-dom'
import { ArrowLeft, CheckCircle, XCircle } from 'lucide-react'
import { useObtenerOP, useCausarOP, useAnularOP } from '../hooks/use-ops'
import { LoadingFallback } from '@/shared/components/LoadingFallback'
import { formatCOP, formatFechaLarga } from '@/shared/lib/format'
import type { EstadoOP } from '@/types'

const ESTADO_LABELS: Record<EstadoOP, string> = {
  ELABORADA: 'Elaborada',
  CAUSADA: 'Causada',
  PAGADA: 'Pagada',
  ANULADA: 'Anulada',
}

export function DetalleOPPage() {
  const { id } = useParams<{ id: string }>()
  const navigate = useNavigate()
  const { data: op, isLoading, isError } = useObtenerOP(id!)
  const causar = useCausarOP()
  const anular = useAnularOP()

  if (isLoading) return <LoadingFallback text="Cargando OP…" />
  if (isError || !op)
    return (
      <div className="rounded-lg border border-red-200 bg-red-50 p-6 text-sm text-red-600">
        No se pudo cargar la obligación.{' '}
        <Link to="/obligaciones" className="underline">
          Volver
        </Link>
      </div>
    )

  const esElaborada = op.estado === 'ELABORADA'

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
          {esElaborada && (
            <>
              <button
                onClick={() => causar.mutate(op.id)}
                disabled={causar.isPending}
                className="inline-flex items-center gap-2 rounded-md bg-blue-600 px-3 py-1.5 text-sm font-medium text-white hover:bg-blue-700 disabled:opacity-50"
              >
                <CheckCircle className="h-4 w-4" />
                Causar
              </button>
              <button
                onClick={() => {
                  const motivo = prompt('Motivo de anulación:')
                  if (motivo) anular.mutate({ id: op.id, dto: { motivo } })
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
            <h1 className="font-mono text-2xl font-bold text-neutral-900">{op.numero_op}</h1>
            <p className="mt-1 text-sm text-neutral-500">
              Causada el {formatFechaLarga(op.fecha_causacion)} · Vigencia {op.vigencia_anio}
            </p>
          </div>
          <span className="rounded-full bg-neutral-100 px-3 py-1 text-sm font-medium text-neutral-700">
            {ESTADO_LABELS[op.estado]}
          </span>
        </div>

        <dl className="mt-6 grid grid-cols-2 gap-4 text-sm sm:grid-cols-3">
          <div>
            <dt className="text-neutral-500">Beneficiario</dt>
            <dd className="font-medium text-neutral-900">{op.beneficiario?.nombre ?? '—'}</dd>
          </div>
          <div>
            <dt className="text-neutral-500">Concepto</dt>
            <dd className="font-medium text-neutral-900">{op.concepto ?? '—'}</dd>
          </div>
          <div>
            <dt className="text-neutral-500">Valor total</dt>
            <dd className="font-semibold text-neutral-900">{formatCOP(op.valor_total)}</dd>
          </div>
          <div>
            <dt className="text-neutral-500">Pagado</dt>
            <dd className="font-medium text-neutral-900">{formatCOP(op.valor_pagado)}</dd>
          </div>
          <div>
            <dt className="text-neutral-500">Pendiente</dt>
            <dd className="font-medium text-neutral-900">{formatCOP(op.valor_pendiente)}</dd>
          </div>
        </dl>
      </div>

      <div className="rounded-lg border border-neutral-200 bg-white">
        <div className="border-b border-neutral-200 px-6 py-4">
          <h2 className="text-sm font-semibold text-neutral-900">RPs vinculados</h2>
        </div>
        <table className="min-w-full text-sm">
          <thead className="bg-neutral-50">
            <tr>
              {['RP', 'Concepto', 'Valor OP'].map((h) => (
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
            {op.detalles.map((d) => (
              <tr key={d.id}>
                <td className="px-4 py-3 font-mono text-primary-600">
                  <Link to={`/registros/${d.rp_id}`} className="hover:underline">
                    {d.rp_numero}
                  </Link>
                </td>
                <td className="px-4 py-3 text-neutral-700">{d.concepto ?? '—'}</td>
                <td className="px-4 py-3 font-medium">{formatCOP(d.valor)}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      {op.cronograma.length > 0 && (
        <div className="rounded-lg border border-neutral-200 bg-white">
          <div className="border-b border-neutral-200 px-6 py-4">
            <h2 className="text-sm font-semibold text-neutral-900">Cronograma de pagos</h2>
          </div>
          <table className="min-w-full text-sm">
            <thead className="bg-neutral-50">
              <tr>
                {['Cuota', 'Vencimiento', 'Valor', 'Estado'].map((h) => (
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
              {op.cronograma.map((c) => (
                <tr key={c.id}>
                  <td className="px-4 py-3">{c.numero_cuota}</td>
                  <td className="px-4 py-3">{formatFechaLarga(c.fecha_vencimiento)}</td>
                  <td className="px-4 py-3 font-medium">{formatCOP(c.valor)}</td>
                  <td className="px-4 py-3">
                    {c.pagado ? (
                      <span className="text-green-600">Pagada</span>
                    ) : (
                      <span className="text-yellow-600">Pendiente</span>
                    )}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  )
}
