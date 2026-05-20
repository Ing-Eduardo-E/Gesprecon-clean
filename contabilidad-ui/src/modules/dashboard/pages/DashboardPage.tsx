import { formatCOP } from '@/shared/lib/format'

const STATS = [
  { label: 'Asientos del período', value: '—', sub: 'Sin datos' },
  { label: 'Débitos totales', value: '—', sub: 'Sin datos' },
  { label: 'Créditos totales', value: '—', sub: 'Sin datos' },
  { label: 'Asientos pendientes', value: '—', sub: 'Sin datos' },
]

export function DashboardPage() {
  void formatCOP // imported to avoid unused import error in future use
  return (
    <div className="space-y-6">
      <header>
        <h1 className="text-2xl font-bold text-neutral-900">Tablero — Contabilidad</h1>
        <p className="text-sm text-neutral-500">Resumen del período contable activo</p>
      </header>

      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-4">
        {STATS.map((s) => (
          <div
            key={s.label}
            className="rounded-lg border border-neutral-200 bg-white p-5 shadow-sm"
          >
            <p className="text-xs font-medium uppercase tracking-wide text-neutral-500">
              {s.label}
            </p>
            <p className="mt-2 text-2xl font-bold text-neutral-900">{s.value}</p>
            <p className="mt-1 text-xs text-neutral-400">{s.sub}</p>
          </div>
        ))}
      </div>

      <div className="rounded-lg border border-neutral-200 bg-white p-6">
        <h2 className="mb-4 text-sm font-semibold text-neutral-700">Módulos disponibles</h2>
        <ul className="grid grid-cols-2 gap-2 sm:grid-cols-3">
          {[
            'Plan de Cuentas',
            'Períodos Contables',
            'Asientos Contables',
            'Libro Mayor',
            'Balance de Comprobación',
            'Estados Financieros',
            'Comprobantes Nómina',
            'Reportes',
          ].map((m) => (
            <li
              key={m}
              className="rounded-md bg-primary-50 px-3 py-2 text-xs font-medium text-primary-700"
            >
              {m}
            </li>
          ))}
        </ul>
      </div>
    </div>
  )
}
