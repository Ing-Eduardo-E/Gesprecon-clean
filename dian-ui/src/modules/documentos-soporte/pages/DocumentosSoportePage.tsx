import { Link } from 'react-router-dom'
import { useListarDocumentos } from '../hooks/useDocumentosSoporte'
import { useDocumentosFiltrosStore } from '../stores/filtros-store'
import type { EstadoDian } from '@/types'
import type { DocumentoSoporte } from '../types'
import { cn } from '@/shared/lib/cn'

const ESTADO_LABELS: Record<EstadoDian, string> = {
  PENDIENTE:      'Pendiente',
  ENVIANDO:       'Enviando',
  EN_VALIDACION:  'En validación',
  ACEPTADO:       'Aceptado',
  RECHAZADO:      'Rechazado',
  ANULADO:        'Anulado',
}

const ESTADO_COLORS: Record<EstadoDian, string> = {
  PENDIENTE:      'bg-neutral-100 text-neutral-700',
  ENVIANDO:       'bg-blue-100 text-blue-700',
  EN_VALIDACION:  'bg-yellow-100 text-yellow-700',
  ACEPTADO:       'bg-green-100 text-green-700',
  RECHAZADO:      'bg-red-100 text-red-700',
  ANULADO:        'bg-neutral-200 text-neutral-500',
}

function DocRow({ doc }: { doc: DocumentoSoporte }) {
  return (
    <tr className="border-b border-neutral-100 hover:bg-neutral-50">
      <td className="px-4 py-3 text-sm font-medium text-primary-600">
        <Link to={`/documentos-soporte/${doc.id}`}>{doc.numero_documento}</Link>
      </td>
      <td className="px-4 py-3 text-sm text-neutral-700">{doc.proveedor_nombre}</td>
      <td className="px-4 py-3 text-sm text-neutral-500">{doc.proveedor_nit}</td>
      <td className="px-4 py-3">
        <span className={cn('rounded px-2 py-0.5 text-xs font-medium', ESTADO_COLORS[doc.estado])}>
          {ESTADO_LABELS[doc.estado]}
        </span>
      </td>
      <td className="px-4 py-3 text-right text-sm font-medium text-neutral-700">
        {Number(doc.valor_total).toLocaleString('es-CO', {
          style: 'currency',
          currency: 'COP',
          maximumFractionDigits: 0,
        })}
      </td>
      <td className="px-4 py-3 text-sm text-neutral-400">
        {new Date(doc.fecha_documento).toLocaleDateString('es-CO')}
      </td>
    </tr>
  )
}

export default function DocumentosSoportePage() {
  const { setFiltros, resetFiltros, ...filtros } = useDocumentosFiltrosStore()
  const { data, isLoading, isError } = useListarDocumentos(filtros)

  return (
    <div className="space-y-4">
      <div>
        <h2 className="text-xl font-semibold text-neutral-900">Documentos Soporte</h2>
        <p className="text-sm text-neutral-500">Documentos soporte enviados a la DIAN</p>
      </div>

      <div className="flex flex-wrap gap-3 rounded-lg border border-neutral-200 bg-white p-3">
        <select
          aria-label="Estado del documento"
          className="rounded border border-neutral-200 px-3 py-1.5 text-sm"
          value={filtros.estado ?? ''}
          onChange={(e) => setFiltros({ estado: e.target.value as EstadoDian | '' })}
        >
          <option value="">Todos los estados</option>
          {(Object.keys(ESTADO_LABELS) as EstadoDian[]).map((s) => (
            <option key={s} value={s}>{ESTADO_LABELS[s]}</option>
          ))}
        </select>

        <input
          type="search"
          className="rounded border border-neutral-200 px-3 py-1.5 text-sm"
          placeholder="Buscar proveedor…"
          value={filtros.proveedor ?? ''}
          onChange={(e) => setFiltros({ proveedor: e.target.value })}
        />

        <input
          type="date"
          aria-label="Fecha desde"
          className="rounded border border-neutral-200 px-3 py-1.5 text-sm"
          value={filtros.fecha_desde ?? ''}
          onChange={(e) => setFiltros({ fecha_desde: e.target.value })}
        />
        <span className="flex items-center text-xs text-neutral-400">hasta</span>
        <input
          type="date"
          aria-label="Fecha hasta"
          className="rounded border border-neutral-200 px-3 py-1.5 text-sm"
          value={filtros.fecha_hasta ?? ''}
          onChange={(e) => setFiltros({ fecha_hasta: e.target.value })}
        />

        <button
          type="button"
          onClick={() => resetFiltros()}
          className="rounded border border-neutral-200 px-3 py-1.5 text-sm text-neutral-500 hover:bg-neutral-50"
        >
          Limpiar
        </button>
      </div>

      {isError && (
        <div className="rounded border border-red-200 bg-red-50 p-4 text-sm text-red-600">
          Error al cargar los documentos.
        </div>
      )}

      <div className="overflow-hidden rounded-lg border border-neutral-200 bg-white">
        <table className="min-w-full">
          <thead>
            <tr className="border-b border-neutral-200 bg-neutral-50 text-left text-xs font-semibold uppercase tracking-wider text-neutral-500">
              <th className="px-4 py-3">Número</th>
              <th className="px-4 py-3">Proveedor</th>
              <th className="px-4 py-3">NIT</th>
              <th className="px-4 py-3">Estado</th>
              <th className="px-4 py-3 text-right">Valor</th>
              <th className="px-4 py-3">Fecha</th>
            </tr>
          </thead>
          <tbody>
            {isLoading
              ? Array.from({ length: 8 }).map((_, i) => (
                  <tr key={i} className="border-b border-neutral-100">
                    {Array.from({ length: 6 }).map((__, j) => (
                      <td key={j} className="px-4 py-3">
                        <div className="h-4 animate-pulse rounded bg-neutral-100" />
                      </td>
                    ))}
                  </tr>
                ))
              : data?.results.map((doc) => <DocRow key={doc.id} doc={doc} />)}
          </tbody>
        </table>

        {data && data.count === 0 && !isLoading && (
          <p className="py-10 text-center text-sm text-neutral-400">
            No se encontraron documentos con los filtros seleccionados.
          </p>
        )}
      </div>

      {data && (
        <div className="flex items-center justify-between text-xs text-neutral-500">
          <span>{data.count} registros totales</span>
          <div className="flex gap-2">
            <button
              type="button"
              disabled={!data.previous}
              onClick={() => setFiltros({ page: (filtros.page ?? 1) - 1 })}
              className="rounded border px-3 py-1 disabled:opacity-40"
            >
              Anterior
            </button>
            <button
              type="button"
              disabled={!data.next}
              onClick={() => setFiltros({ page: (filtros.page ?? 1) + 1 })}
              className="rounded border px-3 py-1 disabled:opacity-40"
            >
              Siguiente
            </button>
          </div>
        </div>
      )}
    </div>
  )
}
