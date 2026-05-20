import { useNavigate, useParams } from 'react-router-dom'
import { Link } from 'react-router-dom'
import { ArrowLeft, Pencil, CheckCircle, XCircle, Printer } from 'lucide-react'
import { toast } from 'sonner'
import { useObtenerCDP, useCertificarCDP, useAnularCDP } from '../hooks/use-cdps'
import { LoadingFallback } from '@/shared/components/LoadingFallback'
import { formatCOP, formatFechaLarga } from '@/shared/lib/format'
import type { EstadoCDP } from '@/types'
import { cdpService } from '../services/cdp-service'

const ESTADO_LABELS: Record<EstadoCDP, string> = {
  ELABORADO: 'Elaborado',
  CERTIFICADO: 'Certificado',
  ANULADO: 'Anulado',
  EXPIRADO: 'Expirado',
}

export function DetalleCDPPage() {
  const { id } = useParams<{ id: string }>()
  const navigate = useNavigate()
  const { data: cdp, isLoading, isError } = useObtenerCDP(id!)
  const certificar = useCertificarCDP()
  const anular = useAnularCDP()

  if (isLoading) return <LoadingFallback text="Cargando CDP…" />
  if (isError || !cdp)
    return (
      <div className="rounded-lg border border-red-200 bg-red-50 p-6 text-sm text-red-600">
        No se pudo cargar el CDP.
        <Link to="/disponibilidades" className="ml-2 underline">
          Volver al listado
        </Link>
      </div>
    )

  const esBorrador = cdp.estado === 'ELABORADO'

  async function handleImprimir() {
    try {
      const blob = await cdpService.imprimirPdf(cdp!.id)
      const url = URL.createObjectURL(blob)
      window.open(url, '_blank')
    } catch {
      toast.error('No se pudo generar el PDF')
    }
  }

  return (
    <div className="space-y-6">
      {/* Back + Acciones */}
      <div className="flex items-center justify-between">
        <button
          onClick={() => navigate(-1)}
          className="inline-flex items-center gap-1 text-sm text-neutral-500 hover:text-neutral-900"
        >
          <ArrowLeft className="h-4 w-4" />
          Volver
        </button>
        <div className="flex gap-2">
          <button
            onClick={handleImprimir}
            className="inline-flex items-center gap-2 rounded-md border border-neutral-300 px-3 py-1.5 text-sm hover:bg-neutral-50"
          >
            <Printer className="h-4 w-4" />
            Imprimir
          </button>
          {esBorrador && (
            <>
              <Link
                to={`/disponibilidades/${cdp.id}/editar`}
                className="inline-flex items-center gap-2 rounded-md border border-neutral-300 px-3 py-1.5 text-sm hover:bg-neutral-50"
              >
                <Pencil className="h-4 w-4" />
                Editar
              </Link>
              <button
                onClick={() => certificar.mutate(cdp.id)}
                disabled={certificar.isPending}
                className="inline-flex items-center gap-2 rounded-md bg-green-600 px-3 py-1.5 text-sm font-medium text-white hover:bg-green-700 disabled:opacity-50"
              >
                <CheckCircle className="h-4 w-4" />
                Certificar
              </button>
              <button
                onClick={() => {
                  const motivo = prompt('Motivo de anulación:')
                  if (motivo) anular.mutate({ id: cdp.id, dto: { motivo } })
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

      {/* Cabecera del documento */}
      <div className="rounded-lg border border-neutral-200 bg-white p-6">
        <div className="flex items-start justify-between">
          <div>
            <h1 className="font-mono text-2xl font-bold text-neutral-900">{cdp.numero_cdp}</h1>
            <p className="mt-1 text-sm text-neutral-500">
              Expedido el {formatFechaLarga(cdp.fecha_expedicion)} · Vigencia {cdp.vigencia_anio}
            </p>
          </div>
          <span className="rounded-full bg-neutral-100 px-3 py-1 text-sm font-medium text-neutral-700">
            {ESTADO_LABELS[cdp.estado]}
          </span>
        </div>

        <dl className="mt-6 grid grid-cols-2 gap-4 text-sm sm:grid-cols-3">
          <div>
            <dt className="text-neutral-500">Beneficiario</dt>
            <dd className="font-medium text-neutral-900">
              {cdp.beneficiario ? cdp.beneficiario.nombre : '—'}
            </dd>
          </div>
          <div>
            <dt className="text-neutral-500">Valor total</dt>
            <dd className="font-semibold text-neutral-900">{formatCOP(cdp.valor_total)}</dd>
          </div>
          <div>
            <dt className="text-neutral-500">Comprometido</dt>
            <dd className="font-medium text-neutral-900">{formatCOP(cdp.valor_comprometido)}</dd>
          </div>
          <div>
            <dt className="text-neutral-500">Disponible</dt>
            <dd className="font-medium text-neutral-900">{formatCOP(cdp.valor_disponible)}</dd>
          </div>
          <div>
            <dt className="text-neutral-500">Expedido por</dt>
            <dd className="font-medium text-neutral-900">{cdp.expedido_por}</dd>
          </div>
          {cdp.motivo_anulacion && (
            <div className="col-span-full">
              <dt className="text-red-500">Motivo de anulación</dt>
              <dd className="text-red-700">{cdp.motivo_anulacion}</dd>
            </div>
          )}
        </dl>
      </div>

      {/* Detalles de rubros */}
      <div className="rounded-lg border border-neutral-200 bg-white">
        <div className="border-b border-neutral-200 px-6 py-4">
          <h2 className="text-sm font-semibold text-neutral-900">Rubros presupuestales</h2>
        </div>
        <table className="min-w-full text-sm">
          <thead className="bg-neutral-50">
            <tr>
              {['Código', 'Rubro', 'Valor CDP', 'Disponible rubro'].map((h) => (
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
            {cdp.detalles.map((d) => (
              <tr key={d.id}>
                <td className="px-4 py-3 font-mono text-neutral-700">{d.rubro.codigo}</td>
                <td className="px-4 py-3 text-neutral-900">{d.rubro.nombre}</td>
                <td className="px-4 py-3 font-medium text-neutral-900">{formatCOP(d.valor)}</td>
                <td className="px-4 py-3 text-neutral-500">{formatCOP(d.rubro.disponible)}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      {cdp.observaciones && (
        <div className="rounded-lg border border-neutral-200 bg-white p-6">
          <h2 className="mb-2 text-sm font-semibold text-neutral-900">Observaciones</h2>
          <p className="whitespace-pre-wrap text-sm text-neutral-700">{cdp.observaciones}</p>
        </div>
      )}
    </div>
  )
}
