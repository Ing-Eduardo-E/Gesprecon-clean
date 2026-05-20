import { NavLink } from 'react-router-dom'
import {
  FileText,
  Receipt,
  StickyNote,
  Activity,
  LayoutDashboard,
} from 'lucide-react'
import { cn } from '@/shared/lib/cn'

type NavItem = {
  to: string
  label: string
  icon: React.ElementType
}

const NAV_ITEMS: NavItem[] = [
  { to: '/dashboard',           label: 'Dashboard',           icon: LayoutDashboard },
  { to: '/nomina-electronica',  label: 'Nómina Electrónica',  icon: FileText },
  { to: '/documentos-soporte',  label: 'Documentos Soporte',  icon: Receipt },
  { to: '/notas',               label: 'Notas',               icon: StickyNote },
  { to: '/tracking',            label: 'Tracking',            icon: Activity },
]

export function Sidebar() {
  return (
    <aside className="flex w-56 flex-col border-r border-neutral-200 bg-white">
      <div className="flex h-14 shrink-0 items-center gap-2 border-b border-neutral-200 px-4">
        <span className="text-sm font-bold uppercase tracking-widest text-primary-700">
          GESPRECON
        </span>
        <span className="rounded bg-primary-100 px-1.5 py-0.5 text-[10px] font-semibold uppercase text-primary-700">
          DIAN
        </span>
      </div>

      <nav className="flex-1 space-y-0.5 overflow-y-auto p-2">
        {NAV_ITEMS.map(({ to, label, icon: Icon }) => (
          <NavLink
            key={to}
            to={to}
            className={({ isActive }) =>
              cn(
                'flex items-center gap-3 rounded-md px-3 py-2 text-sm font-medium transition-colors',
                isActive
                  ? 'bg-primary-50 text-primary-700'
                  : 'text-neutral-600 hover:bg-neutral-100 hover:text-neutral-900',
              )
            }
          >
            <Icon className="h-4 w-4 shrink-0" aria-hidden="true" />
            {label}
          </NavLink>
        ))}
      </nav>
    </aside>
  )
}
