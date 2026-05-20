import { useBalance } from '../hooks/useBalance'
import { LoadingFallback } from '@/shared/components/LoadingFallback'
import { formatCOP } from '@/shared/lib/format'
import type { FilaBalance } from '../services/balanceService'

function FilaRow({ fila }: { fila: FilaBalance }) {
  return (
    <tr className="border-b border-neutral-100 hover:bg-neutral-50">
      <td
        className="px-3 py-2 font-mono text-sm text-neutral-700 pl-nivel-balance"
        data-nivel={fila.nivel}
      >
        {fila.cuenta_codigo}
      </td>
      <td className="px-3 py-2 text-sm text-neutral-900">{fila.cuenta_nombre}</td>
      <td className="px-3 py-2 text-right font-mono text-xs text-green-700">
        {parseFloat(fila.saldo_inicial_debito) > 0 ? formatCOP(fila.saldo_inicial_debito) : '—'}
      </td>
      <td className="px-3 py-2 text-right font-mono text-xs text-blue-700">
        {parseFloat(fila.saldo_inicial_credito) > 0
          ? formatCOP(fila.saldo_inicial_credito)
          : '—'}
      </td>
      <td className="px-3 py-2 text-right font-mono text-xs text-green-700">
        {parseFloat(fila.movimiento_debito) > 0 ? formatCOP(fila.movimiento_debito) : '—'}
      </td>
      <td className="px-3 py-2 text-right font-mono text-xs text-blue-700">
        {parseFloat(fila.movimiento_credito) > 0 ? formatCOP(fila.movimiento_credito) : '—'}
      </td>
      <td className="px-3 py-2 text-right font-mono text-xs text-green-700">
        {parseFloat(fila.saldo_final_debito) > 0 ? formatCOP(fila.saldo_final_debito) : '—'}
      </td>
      <td className="px-3 py-2 text-right font-mono text-xs text-blue-700">
        {parseFloat(fila.saldo_final_credito) > 0 ? formatCOP(fila.saldo_final_credito) : '—'}
      </td>
    </tr>
  )
}

export function BalanceComprobacionPage() {
  const { data, isLoading, isError } = useBalance()

  if (isLoading) return <LoadingFallback text="Cargando balance de comprobación..." />

  if (isError) {
    return (
      <div className="rounded-md border border-red-200 bg-red-50 p-4 text-sm text-red-700">
        Error al cargar el balance de comprobación.
      </div>
    )
  }

  if (!data) {
    return (
      <div className="space-y-4">
        <header>
          <h1 className="text-2xl font-bold text-neutral-900">Balance de Comprobación</h1>
        </header>
        <div className="rounded-md border border-neutral-200 bg-neutral-50 p-8 text-center text-sm text-neutral-500">
          No hay datos de balance para el período actual
        </div>
      </div>
    )
  }

  return (
    <div className="space-y-4">
      <header className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold text-neutral-900">Balance de Comprobación</h1>
          <p className="text-sm text-neutral-500">
            {data.periodo_nombre} · Vigencia {data.vigencia_anio}
          </p>
        </div>
        {data.cuadrado ? (
          <span className="rounded-full bg-green-100 px-3 py-1 text-sm font-medium text-green-700">
            Cuadrado ✓
          </span>
        ) : (
          <span className="rounded-full bg-red-100 px-3 py-1 text-sm font-medium text-red-700">
            No cuadrado ✗
          </span>
        )}
      </header>

      <div className="overflow-x-auto rounded-lg border border-neutral-200 bg-white">
        <table className="w-full text-left">
          <thead className="border-b border-neutral-200 bg-neutral-50">
            <tr>
              <th className="px-3 py-3 text-xs font-medium uppercase tracking-wide text-neutral-500">
                Código
              </th>
              <th className="px-3 py-3 text-xs font-medium uppercase tracking-wide text-neutral-500">
                Cuenta
              </th>
              <th
                colSpan={2}
                className="px-3 py-3 text-center text-xs font-medium uppercase tracking-wide text-neutral-500"
              >
                Saldo Inicial
              </th>
              <th
                colSpan={2}
                className="px-3 py-3 text-center text-xs font-medium uppercase tracking-wide text-neutral-500"
              >
                Movimientos
              </th>
              <th
                colSpan={2}
                className="px-3 py-3 text-center text-xs font-medium uppercase tracking-wide text-neutral-500"
              >
                Saldo Final
              </th>
            </tr>
            <tr className="border-b border-neutral-200 bg-neutral-50">
              <td colSpan={2} />
              {['Débito', 'Crédito', 'Débito', 'Crédito', 'Débito', 'Crédito'].map((h, i) => (
                <th
                  key={`${h}-${i}`}
                  className="px-3 py-1 text-right text-xs font-medium text-neutral-400"
                >
                  {h}
                </th>
              ))}
            </tr>
          </thead>
          <tbody>
            {data.filas.length === 0 ? (
              <tr>
                <td colSpan={8} className="py-8 text-center text-sm text-neutral-400">
                  Sin movimientos en el período
                </td>
              </tr>
            ) : (
              data.filas.map((f) => <FilaRow key={f.cuenta_id} fila={f} />)
            )}
          </tbody>
          <tfoot className="border-t-2 border-neutral-200 bg-neutral-50 font-semibold">
            <tr>
              <td colSpan={2} className="px-3 py-2 text-sm text-neutral-600">
                TOTALES
              </td>
              <td className="px-3 py-2 text-right font-mono text-sm text-green-700">
                {formatCOP(data.total_debito)}
              </td>
              <td className="px-3 py-2 text-right font-mono text-sm text-blue-700">
                {formatCOP(data.total_credito)}
              </td>
              <td colSpan={4} />
            </tr>
          </tfoot>
        </table>
      </div>
    </div>
  )
}
