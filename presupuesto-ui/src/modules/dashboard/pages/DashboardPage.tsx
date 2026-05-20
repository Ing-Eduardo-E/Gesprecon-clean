export function DashboardPage() {
  return (
    <div className="animate-fade-in space-y-6">
      <div>
        <h1 className="text-xl font-semibold text-neutral-900">Dashboard Presupuestal</h1>
        <p className="mt-1 text-sm text-neutral-500">
          Resumen del ciclo presupuestal: CDP → RP → OP → PP.
        </p>
      </div>
      <div className="grid grid-cols-2 gap-4 lg:grid-cols-4">
        {['CDPs activos', 'RPs expedidos', 'OPs causadas', 'PPs pagados'].map((label) => (
          <div key={label} className="rounded-lg border border-neutral-200 bg-white p-5">
            <p className="text-xs font-medium uppercase tracking-wide text-neutral-400">{label}</p>
            <p className="mt-2 text-2xl font-bold text-neutral-900">—</p>
          </div>
        ))}
      </div>
      <div className="rounded-lg border border-neutral-200 bg-white p-6 text-center text-sm text-neutral-400">
        Módulo en construcción — próximamente gráficas de ejecución presupuestal.
      </div>
    </div>
  )
}
