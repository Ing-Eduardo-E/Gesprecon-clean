import { useState } from 'react'
import { useQuery } from '@tanstack/react-query'
import { estadosService, type TipoEstadoFinanciero } from '../services/estadosService'
import { estadosQueryKeys } from '../hooks/estadosQueryKeys'
import { LoadingFallback } from '@/shared/components/LoadingFallback'
import { formatCOP } from '@/shared/lib/format'
import type { LineaEstado } from '../services/estadosService'

const TIPOS: { value: TipoEstadoFinanciero; label: string }[] = [
  { value: 'SITUACION_FINANCIERA', label: 'Estado de Situación Financiera' },
  { value: 'RESULTADOS', label: 'Estado de Resultados' },
  { value: 'FLUJO_EFECTIVO', label: 'Estado de Flujo de Efectivo' },
]

function LineaRow({ linea }: { linea: LineaEstado }) {
  return (
    <tr
      className={`border-b border-neutral-100 ${linea.es_subtotal ? 'bg-neutral-50 font-semibold' : 'hover:bg-neutral-50'}`}
    >
      <td
        className="px-3 py-2 text-sm text-neutral-700 pl-nivel-estados"
        data-nivel={linea.nivel}
      >
        {linea.codigo}
      </td>
      <td className="px-3 py-2 text-sm text-neutral-900">{linea.descripcion}</td>
      <td className="px-3 py-2 text-right font-mono text-sm text-neutral-800">
        {formatCOP(linea.valor)}
      </td>
    </tr>
  )
}

export function EstadosFinancierosPage() {
  const [tipo, setTipo] = useState<TipoEstadoFinanciero>('SITUACION_FINANCIERA')

  const { data, isLoading, isError } = useQuery({
    queryKey: estadosQueryKeys.estado({ tipo }),
    queryFn: () => estadosService.obtenerEstado({ tipo }),
    staleTime: 5 * 60_000,
    refetchOnWindowFocus: false,
  })

  return (
    <div className="space-y-4">
      <header>
        <h1 className="text-2xl font-bold text-neutral-900">Estados Financieros</h1>
        <p className="text-sm text-neutral-500">Normativa NICSP / CGN</p>
      </header>

      {/* Selector de tipo */}
      <div className="flex flex-wrap gap-2">
        {TIPOS.map((t) => (
          <button
            key={t.value}
            onClick={() => setTipo(t.value)}
            className={`rounded-full px-4 py-1.5 text-sm font-medium transition-colors ${
              tipo === t.value
                ? 'bg-primary-600 text-white'
                : 'border border-neutral-200 bg-white text-neutral-600 hover:bg-neutral-50'
            }`}
          >
            {t.label}
          </button>
        ))}
      </div>

      {isLoading && <LoadingFallback text="Cargando estado financiero..." />}

      {isError && (
        <div className="rounded-md border border-red-200 bg-red-50 p-4 text-sm text-red-700">
          Error al cargar el estado financiero.
        </div>
      )}

      {data && (
        <div className="rounded-lg border border-neutral-200 bg-white">
          <div className="border-b border-neutral-200 px-4 py-3">
            <h2 className="font-semibold text-neutral-900">{data.titulo}</h2>
            <p className="text-xs text-neutral-500">{data.periodo_nombre}</p>
          </div>
          <div className="overflow-x-auto">
            <table className="w-full text-left">
              <thead className="border-b border-neutral-200 bg-neutral-50">
                <tr>
                  {['Código', 'Descripción', 'Valor'].map((h) => (
                    <th
                      key={h}
                      className="px-3 py-2 text-xs font-medium uppercase tracking-wide text-neutral-500"
                    >
                      {h}
                    </th>
                  ))}
                </tr>
              </thead>
              <tbody>
                {data.lineas.length === 0 ? (
                  <tr>
                    <td colSpan={3} className="py-8 text-center text-sm text-neutral-400">
                      Sin datos para este período
                    </td>
                  </tr>
                ) : (
                  data.lineas.map((l) => <LineaRow key={l.id} linea={l} />)
                )}
              </tbody>
            </table>
          </div>
        </div>
      )}
    </div>
  )
}
