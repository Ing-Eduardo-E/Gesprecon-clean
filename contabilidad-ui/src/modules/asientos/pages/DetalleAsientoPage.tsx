import { useParams, Link } from 'react-router-dom'
import { useObtenerAsiento, useAprobarAsiento, useAnularAsiento } from '../hooks/useAsientos'
import { LoadingFallback } from '@/shared/components/LoadingFallback'
import { formatDate, formatCOP } from '@/shared/lib/format'
import { usePermiso } from '@/shared/hooks/usePermiso'
import type { DetalleAsiento } from '../services/asientosService'

function DetalleRow({ detalle }: { detalle: DetalleAsiento }) {
  return (
    <tr className="border-b border-neutral-100">
      <td className="px-4 py-2 font-mono text-sm">{detalle.cuenta_codigo}</td>
      <td className="px-4 py-2 text-sm text-neutral-700">{detalle.cuenta_nombre}</td>
      <td className="px-4 py-2 text-sm text-neutral-500">{detalle.descripcion}</td>
      <td className="px-4 py-2 text-right font-mono text-sm text-green-700">
        {parseFloat(detalle.debito) > 0 ? formatCOP(detalle.debito) : '—'}
      </td>
      <td className="px-4 py-2 text-right font-mono text-sm text-blue-700">
        {parseFloat(detalle.credito) > 0 ? formatCOP(detalle.credito) : '—'}
      </td>
    </tr>
  )
}

export function DetalleAsientoPage() {
  const { id } = useParams<{ id: string }>()
  const idNum = parseInt(id ?? '0', 10)

  const { data: asiento, isLoading, isError } = useObtenerAsiento(idNum)
  const aprobar = useAprobarAsiento()
  const anular = useAnularAsiento()

  const canAprobar = usePermiso('contabilidad.asientos.aprobar')
  const canAnular = usePermiso('contabilidad.asientos.anular')

  if (isLoading) return <LoadingFallback text="Cargando asiento contable..." />

  if (isError || !asiento) {
    return (
      <div className="rounded-md border border-red-200 bg-red-50 p-4 text-sm text-red-700">
        Asiento no encontrado.
      </div>
    )
  }

  return (
    <div className="space-y-6">
      <header className="flex items-center justify-between">
        <div>
          <div className="mb-1 flex items-center gap-2">
            <Link to="/asientos" className="text-sm text-primary-600 hover:underline">
              ← Asientos
            </Link>
          </div>
          <h1 className="text-2xl font-bold text-neutral-900">
            Asiento {asiento.numero}
          </h1>
          <p className="text-sm text-neutral-500">
            {asiento.tipo} · {asiento.periodo_nombre}
          </p>
        </div>
        <div className="flex gap-2">
          {asiento.estado === 'BORRADOR' && canAprobar && (
            <button
              onClick={() => aprobar.mutate(asiento.id)}
              disabled={aprobar.isPending || !asiento.cuadrado}
              className="rounded-md bg-green-600 px-4 py-2 text-sm font-medium text-white hover:bg-green-700 disabled:opacity-50"
            >
              Aprobar
            </button>
          )}
          {asiento.estado !== 'ANULADO' && canAnular && (
            <button
              onClick={() => {
                const motivo = window.prompt('Motivo de anulación:')
                if (motivo) anular.mutate({ id: asiento.id, motivo })
              }}
              disabled={anular.isPending}
              className="rounded-md border border-red-300 px-4 py-2 text-sm font-medium text-red-700 hover:bg-red-50 disabled:opacity-50"
            >
              Anular
            </button>
          )}
        </div>
      </header>

      {/* Datos generales */}
      <div className="grid grid-cols-2 gap-4 rounded-lg border border-neutral-200 bg-white p-6 sm:grid-cols-4">
        {[
          { label: 'Número', value: asiento.numero },
          { label: 'Fecha', value: formatDate(asiento.fecha) },
          { label: 'Estado', value: asiento.estado },
          { label: 'Cuadrado', value: asiento.cuadrado ? 'Sí' : 'No' },
          { label: 'Elaborado por', value: asiento.elaborado_por_nombre },
          { label: 'Aprobado por', value: asiento.aprobado_por_nombre ?? '—' },
          { label: 'Total débito', value: formatCOP(asiento.total_debito) },
          { label: 'Total crédito', value: formatCOP(asiento.total_credito) },
        ].map(({ label, value }) => (
          <div key={label}>
            <p className="text-xs text-neutral-500">{label}</p>
            <p className="mt-0.5 text-sm font-medium text-neutral-900">{value}</p>
          </div>
        ))}
      </div>

      <div>
        <p className="mb-1 text-xs text-neutral-500">Descripción</p>
        <p className="text-sm text-neutral-900">{asiento.descripcion}</p>
      </div>

      {/* Detalles */}
      <div className="overflow-x-auto rounded-lg border border-neutral-200 bg-white">
        <table className="w-full text-left">
          <thead className="border-b border-neutral-200 bg-neutral-50">
            <tr>
              {['Código', 'Cuenta', 'Descripción', 'Débito', 'Crédito'].map((h) => (
                <th
                  key={h}
                  className="px-4 py-3 text-xs font-medium uppercase tracking-wide text-neutral-500"
                >
                  {h}
                </th>
              ))}
            </tr>
          </thead>
          <tbody>
            {asiento.detalles.map((d) => (
              <DetalleRow key={d.id} detalle={d} />
            ))}
          </tbody>
          <tfoot className="border-t-2 border-neutral-200 bg-neutral-50 font-semibold">
            <tr>
              <td colSpan={3} className="px-4 py-2 text-sm text-neutral-600">
                TOTALES
              </td>
              <td className="px-4 py-2 text-right font-mono text-sm text-green-700">
                {formatCOP(asiento.total_debito)}
              </td>
              <td className="px-4 py-2 text-right font-mono text-sm text-blue-700">
                {formatCOP(asiento.total_credito)}
              </td>
            </tr>
          </tfoot>
        </table>
      </div>
    </div>
  )
}
