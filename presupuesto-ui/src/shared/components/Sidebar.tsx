import { NavLink } from 'react-router-dom'
import {
  LayoutDashboard,
  FileText,
  ClipboardList,
  BookOpen,
  Banknote,
  Layers,
  GitMerge,
  Calendar,
  TrendingUp,
  BarChart3,
} from 'lucide-react'
import { cn } from '@/shared/lib/cn'

const NAV_ITEMS = [
  { to: '/dashboard',        label: 'Dashboard',        Icon: LayoutDashboard },
  { to: '/rubros',           label: 'Rubros',           Icon: Layers },
  { to: '/disponibilidades', label: 'CDPs',             Icon: FileText },
  { to: '/registros',        label: 'Registros (RP)',   Icon: ClipboardList },
  { to: '/obligaciones',     label: 'Obligaciones (OP)', Icon: BookOpen },
  { to: '/pagos',            label: 'Pagos (PP)',        Icon: Banknote },
  { to: '/ingresos',         label: 'Ingresos',         Icon: TrendingUp },
  { to: '/modificaciones',   label: 'Modificaciones',   Icon: GitMerge },
  { to: '/vigencias',        label: 'Vigencias',        Icon: Calendar },
  { to: '/reportes',         label: 'Reportes',         Icon: BarChart3 },
]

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
          Presupuesto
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
    </aside>
  )
}
