import { useListarCuentas } from '../hooks/usePlanCuentas'
import { LoadingFallback } from '@/shared/components/LoadingFallback'
import type { CuentaContable } from '../services/planCuentasService'

function CuentaRow({ cuenta }: { cuenta: CuentaContable }) {
  return (
    <tr className="border-b border-neutral-100 hover:bg-neutral-50">
      <td className="px-4 py-2 font-mono text-sm text-neutral-700">{cuenta.codigo}</td>
      <td
        className="px-4 py-2 text-sm text-neutral-900 pl-nivel-plan"
        data-nivel={cuenta.nivel}
      >
        {cuenta.nombre}
      </td>
      <td className="px-4 py-2 text-sm text-neutral-500">{cuenta.clase}</td>
      <td className="px-4 py-2 text-sm text-neutral-500">{cuenta.naturaleza}</td>
      <td className="px-4 py-2 text-sm">
        {cuenta.activa ? (
          <span className="rounded-full bg-green-100 px-2 py-0.5 text-xs text-green-700">
            Activa
          </span>
        ) : (
          <span className="rounded-full bg-neutral-100 px-2 py-0.5 text-xs text-neutral-500">
            Inactiva
          </span>
        )}
      </td>
    </tr>
  )
}

export function PlanCuentasPage() {
  const { data, isLoading, isError } = useListarCuentas({ page_size: 100 })

  if (isLoading) return <LoadingFallback text="Cargando plan de cuentas..." />

  if (isError) {
    return (
      <div className="rounded-md border border-red-200 bg-red-50 p-4 text-sm text-red-700">
        Error al cargar el plan de cuentas.
      </div>
    )
  }

  const cuentas = data?.results ?? []

  return (
    <div className="space-y-4">
      <header>
        <h1 className="text-2xl font-bold text-neutral-900">Plan de Cuentas</h1>
        <p className="text-sm text-neutral-500">{data?.count ?? 0} cuentas registradas</p>
      </header>

      <div className="overflow-x-auto rounded-lg border border-neutral-200 bg-white">
        <table className="w-full text-left">
          <thead className="border-b border-neutral-200 bg-neutral-50">
            <tr>
              <th className="px-4 py-3 text-xs font-medium uppercase tracking-wide text-neutral-500">
                Código
              </th>
              <th className="px-4 py-3 text-xs font-medium uppercase tracking-wide text-neutral-500">
                Nombre
              </th>
              <th className="px-4 py-3 text-xs font-medium uppercase tracking-wide text-neutral-500">
                Clase
              </th>
              <th className="px-4 py-3 text-xs font-medium uppercase tracking-wide text-neutral-500">
                Naturaleza
              </th>
              <th className="px-4 py-3 text-xs font-medium uppercase tracking-wide text-neutral-500">
                Estado
              </th>
            </tr>
          </thead>
          <tbody>
            {cuentas.length === 0 ? (
              <tr>
                <td colSpan={5} className="py-8 text-center text-sm text-neutral-400">
                  No hay cuentas registradas
                </td>
              </tr>
            ) : (
              cuentas.map((c) => <CuentaRow key={c.id} cuenta={c} />)
            )}
          </tbody>
        </table>
      </div>
    </div>
  )
}
