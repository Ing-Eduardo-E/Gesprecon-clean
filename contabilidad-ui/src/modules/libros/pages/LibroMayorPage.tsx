import { useFiltrosLibros } from '../stores/filtrosLibrosStore'
import { useLibroMayor } from '../hooks/useLibros'
import { LoadingFallback } from '@/shared/components/LoadingFallback'
import { formatDate, formatCOP } from '@/shared/lib/format'
import type { MovimientoLibro } from '../services/librosService'

function MovimientoRow({ mov }: { mov: MovimientoLibro }) {
  return (
    <tr className="border-b border-neutral-100 hover:bg-neutral-50">
      <td className="px-4 py-2 text-sm text-neutral-500">{formatDate(mov.fecha)}</td>
      <td className="px-4 py-2 font-mono text-sm text-neutral-700">{mov.numero_asiento}</td>
      <td className="px-4 py-2 text-sm text-neutral-700">{mov.descripcion}</td>
      <td className="px-4 py-2 text-right font-mono text-sm text-green-700">
        {parseFloat(mov.debito) > 0 ? formatCOP(mov.debito) : '—'}
      </td>
      <td className="px-4 py-2 text-right font-mono text-sm text-blue-700">
        {parseFloat(mov.credito) > 0 ? formatCOP(mov.credito) : '—'}
      </td>
      <td className="px-4 py-2 text-right font-mono text-sm text-neutral-900">
        {formatCOP(mov.saldo)}
      </td>
    </tr>
  )
}

export function LibroMayorPage() {
  const { cuentaId, fechaDesde, fechaHasta, setFiltros, resetFiltros } = useFiltrosLibros()

  const filtros = {
    ...(cuentaId ? { cuenta_id: cuentaId } : {}),
    ...(fechaDesde ? { fecha_desde: fechaDesde } : {}),
    ...(fechaHasta ? { fecha_hasta: fechaHasta } : {}),
  }

  const { data, isLoading, isError } = useLibroMayor(filtros)
  const cuentas = data?.results ?? []

  return (
    <div className="space-y-6">
      <header>
        <h1 className="text-2xl font-bold text-neutral-900">Libro Mayor</h1>
        <p className="text-sm text-neutral-500">Movimientos por cuenta contable</p>
      </header>

      {/* Filtros */}
      <div className="flex flex-wrap gap-3 rounded-lg border border-neutral-200 bg-white p-4">
        <input
          type="number"
          placeholder="ID Cuenta"
          className="w-32 rounded-md border border-neutral-300 px-3 py-1.5 text-sm"
          value={cuentaId ?? ''}
          onChange={(e) =>
            setFiltros({ cuentaId: e.target.value ? parseInt(e.target.value, 10) : null })
          }
        />
        <input
          type="date"
          title="Fecha desde"
          className="rounded-md border border-neutral-300 px-3 py-1.5 text-sm"
          value={fechaDesde}
          onChange={(e) => setFiltros({ fechaDesde: e.target.value })}
        />
        <input
          type="date"
          title="Fecha hasta"
          className="rounded-md border border-neutral-300 px-3 py-1.5 text-sm"
          value={fechaHasta}
          onChange={(e) => setFiltros({ fechaHasta: e.target.value })}
        />
        <button
          onClick={resetFiltros}
          className="rounded-md border border-neutral-300 px-3 py-1.5 text-sm text-neutral-600 hover:bg-neutral-50"
        >
          Limpiar
        </button>
      </div>

      {!cuentaId && !fechaDesde && (
        <div className="rounded-md border border-neutral-200 bg-neutral-50 p-6 text-center text-sm text-neutral-500">
          Selecciona una cuenta o rango de fechas para consultar el libro mayor
        </div>
      )}

      {isLoading && <LoadingFallback text="Cargando libro mayor..." />}

      {isError && (
        <div className="rounded-md border border-red-200 bg-red-50 p-4 text-sm text-red-700">
          Error al cargar el libro mayor.
        </div>
      )}

      {cuentas.map((cuenta) => (
        <div key={cuenta.cuenta_id} className="space-y-2">
          <div className="flex items-center justify-between">
            <h2 className="font-semibold text-neutral-900">
              {cuenta.cuenta_codigo} — {cuenta.cuenta_nombre}
            </h2>
            <div className="flex gap-4 text-xs text-neutral-500">
              <span>Débito: {formatCOP(cuenta.total_debito)}</span>
              <span>Crédito: {formatCOP(cuenta.total_credito)}</span>
              <span className="font-semibold text-neutral-800">
                Saldo: {formatCOP(cuenta.saldo_final)}
              </span>
            </div>
          </div>
          <div className="overflow-x-auto rounded-lg border border-neutral-200 bg-white">
            <table className="w-full text-left">
              <thead className="border-b border-neutral-200 bg-neutral-50">
                <tr>
                  {['Fecha', 'Asiento', 'Descripción', 'Débito', 'Crédito', 'Saldo'].map((h) => (
                    <th
                      key={h}
                      className="px-4 py-2 text-xs font-medium uppercase tracking-wide text-neutral-500"
                    >
                      {h}
                    </th>
                  ))}
                </tr>
              </thead>
              <tbody>
                {cuenta.movimientos.length === 0 ? (
                  <tr>
                    <td colSpan={6} className="py-6 text-center text-sm text-neutral-400">
                      Sin movimientos
                    </td>
                  </tr>
                ) : (
                  cuenta.movimientos.map((m) => <MovimientoRow key={m.id} mov={m} />)
                )}
              </tbody>
            </table>
          </div>
        </div>
      ))}
    </div>
  )
}
