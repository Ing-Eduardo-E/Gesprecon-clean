import { useState } from 'react'
import { useQuery } from '@tanstack/react-query'
import { api } from '@/shared/api/axios'
import type { ProblemDetails, ListParams, PaginatedResponse } from '@/types'

export type EntradaTracking = {
  id: string
  tipo_documento: 'NOMINA' | 'DOCUMENTO_SOPORTE' | 'NOTA'
  documento_id: string
  documento_numero: string
  evento: string
  descripcion: string
  usuario_nombre: string
  ip_origen: string | null
  created_at: string
}

export type ListarTrackingParams = ListParams & {
  tipo_documento?: 'NOMINA' | 'DOCUMENTO_SOPORTE' | 'NOTA' | ''
  fecha_desde?: string
  fecha_hasta?: string
  search?: string
}

const trackingQueryKeys = {
  all: ['tracking-dian'] as const,
  list: (f: ListarTrackingParams) => [...trackingQueryKeys.all, f] as const,
}

function useListarTracking(filtros: ListarTrackingParams = {}) {
  return useQuery<PaginatedResponse<EntradaTracking>, ProblemDetails>({
    queryKey: trackingQueryKeys.list(filtros),
    queryFn: async () => {
      const { data } = await api.get<PaginatedResponse<EntradaTracking>>(
        '/v1/dian/tracking',
        { params: filtros },
      )
      return data
    },
    placeholderData: (prev) => prev,
  })
}

export default function TrackingPage() {
  const [filtros, setFiltros] = useState<ListarTrackingParams>({ page: 1, page_size: 30 })
  const { data, isLoading, isError } = useListarTracking(filtros)

  const set = (f: Partial<ListarTrackingParams>) =>
    setFiltros((prev) => ({ ...prev, ...f, page: 1 }))

  return (
    <div className="space-y-4">
      <div>
        <h2 className="text-xl font-semibold text-neutral-900">Tracking y Auditoría DIAN</h2>
        <p className="text-sm text-neutral-500">Historial de eventos de integración</p>
      </div>

      <div className="flex flex-wrap gap-3 rounded-lg border border-neutral-200 bg-white p-3">
        <select
          aria-label="Tipo de documento"
          className="rounded border border-neutral-200 px-3 py-1.5 text-sm"
          value={filtros.tipo_documento ?? ''}
          onChange={(e) =>
            set({ tipo_documento: e.target.value as ListarTrackingParams['tipo_documento'] })
          }
        >
          <option value="">Todos los tipos</option>
          <option value="NOMINA">Nómina</option>
          <option value="DOCUMENTO_SOPORTE">Doc. soporte</option>
          <option value="NOTA">Nota</option>
        </select>

        <input
          type="date"
          className="rounded border border-neutral-200 px-3 py-1.5 text-sm"
          aria-label="Fecha desde"
          value={filtros.fecha_desde ?? ''}
          onChange={(e) => set({ fecha_desde: e.target.value })}
        />
        <span className="flex items-center text-xs text-neutral-400">hasta</span>
        <input
          type="date"
          className="rounded border border-neutral-200 px-3 py-1.5 text-sm"
          aria-label="Fecha hasta"
          value={filtros.fecha_hasta ?? ''}
          onChange={(e) => set({ fecha_hasta: e.target.value })}
        />

        <input
          type="search"
          className="rounded border border-neutral-200 px-3 py-1.5 text-sm"
          placeholder="Buscar…"
          value={filtros.search ?? ''}
          onChange={(e) => set({ search: e.target.value })}
        />

        <button
          type="button"
          onClick={() => setFiltros({ page: 1, page_size: 30 })}
          className="rounded border border-neutral-200 px-3 py-1.5 text-sm text-neutral-500 hover:bg-neutral-50"
        >
          Limpiar
        </button>
      </div>

      {isError && (
        <div className="rounded border border-red-200 bg-red-50 p-4 text-sm text-red-600">
          Error al cargar el historial.
        </div>
      )}

      <div className="overflow-hidden rounded-lg border border-neutral-200 bg-white">
        <table className="min-w-full">
          <thead>
            <tr className="border-b border-neutral-200 bg-neutral-50 text-left text-xs font-semibold uppercase tracking-wider text-neutral-500">
              <th className="px-4 py-3">Fecha</th>
              <th className="px-4 py-3">Tipo</th>
              <th className="px-4 py-3">Documento</th>
              <th className="px-4 py-3">Evento</th>
              <th className="px-4 py-3">Descripción</th>
              <th className="px-4 py-3">Usuario</th>
            </tr>
          </thead>
          <tbody>
            {isLoading
              ? Array.from({ length: 10 }).map((_, i) => (
                  <tr key={i} className="border-b border-neutral-100">
                    {Array.from({ length: 6 }).map((__, j) => (
                      <td key={j} className="px-4 py-3">
                        <div className="h-4 animate-pulse rounded bg-neutral-100" />
                      </td>
                    ))}
                  </tr>
                ))
              : data?.results.map((e) => (
                  <tr key={e.id} className="border-b border-neutral-100 hover:bg-neutral-50">
                    <td className="px-4 py-3 text-xs text-neutral-400">
                      {new Date(e.created_at).toLocaleString('es-CO')}
                    </td>
                    <td className="px-4 py-3 text-xs text-neutral-600">{e.tipo_documento}</td>
                    <td className="px-4 py-3 text-sm font-medium text-neutral-700">
                      {e.documento_numero}
                    </td>
                    <td className="px-4 py-3">
                      <span className="rounded bg-neutral-100 px-2 py-0.5 text-xs font-mono text-neutral-600">
                        {e.evento}
                      </span>
                    </td>
                    <td className="max-w-xs truncate px-4 py-3 text-sm text-neutral-600">
                      {e.descripcion}
                    </td>
                    <td className="px-4 py-3 text-sm text-neutral-500">{e.usuario_nombre}</td>
                  </tr>
                ))}
          </tbody>
        </table>
        {data && data.count === 0 && !isLoading && (
          <p className="py-10 text-center text-sm text-neutral-400">Sin registros.</p>
        )}
      </div>

      {data && (
        <div className="flex items-center justify-between text-xs text-neutral-500">
          <span>{data.count} registros</span>
          <div className="flex gap-2">
            <button
              type="button"
              disabled={!data.previous}
              onClick={() => setFiltros((prev) => ({ ...prev, page: (prev.page ?? 1) - 1 }))}
              className="rounded border px-3 py-1 disabled:opacity-40"
            >
              Anterior
            </button>
            <button
              type="button"
              disabled={!data.next}
              onClick={() => setFiltros((prev) => ({ ...prev, page: (prev.page ?? 1) + 1 }))}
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

