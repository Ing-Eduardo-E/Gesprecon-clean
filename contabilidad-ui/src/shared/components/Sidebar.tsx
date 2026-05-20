import { NavLink } from 'react-router-dom'
import { cn } from '@/shared/lib/cn'

const NAV_ITEMS = [
  { to: '/dashboard',           label: 'Tablero' },
  { to: '/plan-cuentas',        label: 'Plan de Cuentas' },
  { to: '/periodos',            label: 'Períodos Contables' },
  { to: '/asientos',            label: 'Asientos Contables' },
  { to: '/libro-mayor',         label: 'Libro Mayor' },
  { to: '/balance-comprobacion', label: 'Balance de Comprobación' },
  { to: '/estados-financieros', label: 'Estados Financieros' },
  { to: '/comprobantes-nomina', label: 'Comprobantes Nómina' },
  { to: '/reportes',            label: 'Reportes' },
] as const

export function Sidebar() {
  return (
    <aside className="flex h-screen w-64 flex-col border-r border-neutral-200 bg-white">
      <div className="flex h-16 items-center border-b border-neutral-200 px-6">
        <span className="text-sm font-bold uppercase tracking-widest text-primary-600">
          Contabilidad
        </span>
      </div>
      <nav className="flex-1 overflow-y-auto p-4">
        <ul className="space-y-1">
          {NAV_ITEMS.map(({ to, label }) => (
            <li key={to}>
              <NavLink
                to={to}
                className={({ isActive }) =>
                  cn(
                    'block rounded-md px-3 py-2 text-sm transition-colors',
                    isActive
                      ? 'bg-primary-50 font-medium text-primary-700'
                      : 'text-neutral-600 hover:bg-neutral-100 hover:text-neutral-900',
                  )
                }
              >
                {label}
              </NavLink>
            </li>
          ))}
        </ul>
      </nav>
    </aside>
  )
}
