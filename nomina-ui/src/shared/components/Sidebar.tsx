import { NavLink } from 'react-router-dom'
import {
  LayoutDashboard,
  Users,
  Calculator,
  FileText,
  Briefcase,
  RotateCcw,
  Building2,
  ClipboardList,
  Play,
  BarChart3,
  Settings,
  Layers,
} from 'lucide-react'
import { cn } from '@/shared/lib/cn'

const NAV_ITEMS = [
  { to: '/dashboard',            label: 'Dashboard',         Icon: LayoutDashboard },
  { to: '/empleados',            label: 'Empleados',         Icon: Users },
  { to: '/liquidacion',          label: 'Liquidación',       Icon: Calculator },
  { to: '/novedades',            label: 'Novedades',         Icon: FileText },
  { to: '/prestaciones',         label: 'Prestaciones',      Icon: Briefcase },
  { to: '/retroactivos',         label: 'Retroactivos',      Icon: RotateCcw },
  { to: '/pila',                 label: 'PILA',              Icon: Building2 },
  { to: '/planillas',            label: 'Planillas',         Icon: ClipboardList },
  { to: '/simulador',            label: 'Simulador',         Icon: Play },
  { to: '/reportes',             label: 'Reportes',          Icon: BarChart3 },
  { to: '/configuracion',        label: 'Configuración',     Icon: Settings },
  { to: '/configuracion-rubros', label: 'Rubros Nómina',     Icon: Layers },
] as const

export function Sidebar() {
  return (
    <aside className="flex w-60 flex-shrink-0 flex-col border-r border-neutral-200 bg-white">
      {/* Logo */}
      <div className="flex h-16 items-center gap-2 border-b border-neutral-200 px-5">
        <div className="flex h-8 w-8 items-center justify-center rounded-md bg-primary-600 text-xs font-bold text-white">
          G
        </div>
        <span className="text-sm font-semibold text-neutral-900">GESPRECON</span>
        <span className="rounded-sm bg-primary-100 px-1.5 py-0.5 text-[10px] font-medium text-primary-700">
          Nómina
        </span>
      </div>

      {/* Navegación */}
      <nav className="flex-1 overflow-y-auto p-3">
        <ul className="space-y-0.5">
          {NAV_ITEMS.map(({ to, label, Icon }) => (
            <li key={to}>
              <NavLink
                to={to}
                className={({ isActive }) =>
                  cn(
                    'flex items-center gap-3 rounded-md px-3 py-2 text-sm font-medium transition-colors',
                    isActive
                      ? 'bg-primary-50 text-primary-700'
                      : 'text-neutral-600 hover:bg-neutral-50 hover:text-neutral-900',
                  )
                }
              >
                <Icon className="h-4 w-4 flex-shrink-0" />
                {label}
              </NavLink>
            </li>
          ))}
        </ul>
      </nav>

      {/* Footer */}
      <div className="border-t border-neutral-200 px-5 py-3">
        <p className="text-[10px] text-neutral-400">v{import.meta.env.VITE_APP_VERSION ?? '0.1.0'}</p>
      </div>
    </aside>
  )
}
