import { useRubrosNomina } from '../hooks/useRubrosNomina'
import { LoadingFallback } from '@/shared/components/LoadingFallback'
import type { TipoRubroNomina } from '../services/rubrosNominaService'

const TIPO_COLORS: Record<TipoRubroNomina, string> = {
  DEVENGO: 'bg-green-100 text-green-700',
  DEDUCCION: 'bg-red-100 text-red-600',
  APORTE_PATRONAL: 'bg-blue-100 text-blue-700',
  PROVISION: 'bg-yellow-100 text-yellow-700',
}

export default function ConfiguracionRubrosPage() {
  const { data, isLoading, isError } = useRubrosNomina()

  return (
    <div className="flex flex-col gap-6">
      <div>
        <h1 className="text-xl font-semibold text-neutral-900">Rubros de Nómina</h1>
        <p className="mt-1 text-sm text-neutral-500">
          Conceptos de devengo, deducciones, aportes patronales y provisiones.
        </p>
      </div>

      {isLoading && <LoadingFallback text="Cargando rubros..." />}

      {isError && (
        <div className="rounded-lg border border-red-200 bg-red-50 p-4 text-sm text-red-700">
          Error al cargar rubros de nómina. Intenta nuevamente.
        </div>
      )}

      {!isLoading && !isError && data && (
        <div className="overflow-hidden rounded-lg border border-neutral-200 bg-white shadow-sm">
          <table className="w-full text-sm">
            <thead className="border-b border-neutral-200 bg-neutral-50">
              <tr>
                <th className="px-4 py-3 text-left font-medium text-neutral-600">Código</th>
                <th className="px-4 py-3 text-left font-medium text-neutral-600">Nombre</th>
                <th className="px-4 py-3 text-left font-medium text-neutral-600">Tipo</th>
                <th className="px-4 py-3 text-left font-medium text-neutral-600">Retención</th>
                <th className="px-4 py-3 text-left font-medium text-neutral-600">Parafiscales</th>
                <th className="px-4 py-3 text-left font-medium text-neutral-600">Estado</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-neutral-100">
              {data.results.map((rubro) => (
                <tr key={rubro.id} className="hover:bg-neutral-50">
                  <td className="px-4 py-3 font-mono text-neutral-600">{rubro.codigo}</td>
                  <td className="px-4 py-3 text-neutral-900">{rubro.nombre}</td>
                  <td className="px-4 py-3">
                    <span
                      className={`rounded-full px-2 py-0.5 text-xs font-medium ${TIPO_COLORS[rubro.tipo] ?? 'bg-neutral-100 text-neutral-600'}`}
                    >
                      {rubro.tipo}
                    </span>
                  </td>
                  <td className="px-4 py-3">
                    <span className={rubro.aplica_retencion ? 'text-green-600' : 'text-neutral-400'}>
                      {rubro.aplica_retencion ? 'Sí' : 'No'}
                    </span>
                  </td>
                  <td className="px-4 py-3">
                    <span
                      className={rubro.aplica_parafiscales ? 'text-green-600' : 'text-neutral-400'}
                    >
                      {rubro.aplica_parafiscales ? 'Sí' : 'No'}
                    </span>
                  </td>
                  <td className="px-4 py-3">
                    <span
                      className={`rounded-full px-2 py-0.5 text-xs font-medium ${rubro.activo ? 'bg-green-100 text-green-700' : 'bg-neutral-100 text-neutral-500'}`}
                    >
                      {rubro.activo ? 'Activo' : 'Inactivo'}
                    </span>
                  </td>
                </tr>
              ))}
              {data.results.length === 0 && (
                <tr>
                  <td colSpan={6} className="px-4 py-8 text-center text-neutral-400">
                    No hay rubros configurados.
                  </td>
                </tr>
              )}
            </tbody>
          </table>
        </div>
      )}
    </div>
  )
}
