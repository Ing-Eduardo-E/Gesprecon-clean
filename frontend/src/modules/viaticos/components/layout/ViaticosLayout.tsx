import { useState, useEffect } from 'react'
import { Outlet, useNavigate, useLocation } from 'react-router-dom'
import { cn } from '@/lib/utils'
import { useTheme } from '@/contexts/ThemeContext'
import { useAuth } from '@/modules/autenticacion'
import { useVigenciaContext } from '@/contexts/VigenciaContextDefinition'
import {
  ArrowLeft,
  Sun,
  Moon,
  Menu,
  X,
  LayoutDashboard,
  FileText,
  Settings,
  ClipboardList,
  MapPin,
  BarChart3,
  Plane,
  ChevronLeft,
  ChevronRight,
} from 'lucide-react'

type MenuItem = {
  label: string
  path: string
  icon: React.ComponentType<{ className?: string }>
}

const MENU_ITEMS: MenuItem[] = [
  { label: 'Dashboard', path: '/dashboard/viaticos', icon: LayoutDashboard },
  { label: 'Comisiones', path: '/dashboard/viaticos/comisiones', icon: Plane },
  { label: 'Escala Viáticos', path: '/dashboard/viaticos/escala', icon: BarChart3 },
  { label: 'Configuración', path: '/dashboard/viaticos/configuracion', icon: Settings },
]

const SIDEBAR_WIDTH_KEY = 'viaticos-sidebar-width'
const SIDEBAR_COLLAPSED_KEY = 'viaticos-sidebar-collapsed'

export function ViaticosLayout({ children }: { children?: React.ReactNode }) {
  const navigate = useNavigate()
  const location = useLocation()
  const { resolvedTheme, toggleTheme } = useTheme()
  const { user } = useAuth()
  const isDark = resolvedTheme === 'dark'

  const [collapsed, setCollapsed] = useState(() => {
    const saved = localStorage.getItem(SIDEBAR_COLLAPSED_KEY)
    return saved === 'true'
  })
  const [mobileSidebarOpen, setMobileSidebarOpen] = useState(false)

  useEffect(() => {
    localStorage.setItem(SIDEBAR_COLLAPSED_KEY, collapsed.toString())
  }, [collapsed])

  const { vigenciaActual } = useVigenciaContext()

  const currentMenuItem = MENU_ITEMS.find((item) =>
    item.path === '/dashboard/viaticos'
      ? location.pathname === '/dashboard/viaticos' || location.pathname === '/dashboard/viaticos/'
      : location.pathname.startsWith(item.path)
  )

  return (
    <div className="flex h-screen bg-viat-bg overflow-hidden transition-colors">
      {/* ── Sidebar Desktop ───────────────────────────── */}
      <aside
        className={cn(
          'hidden lg:flex flex-col border-r border-viat-border bg-viat-sidebar-bg transition-all duration-300',
          collapsed ? 'w-16' : 'w-[260px]'
        )}
      >
        {/* Header */}
        <div className="flex items-center justify-between p-4 border-b border-viat-sidebar-divider h-16">
          {!collapsed && (
            <div className="flex items-center gap-2.5">
              <div className="h-8 w-8 rounded-lg flex items-center justify-center bg-emerald-600 bg-gradient-to-br from-emerald-500 to-teal-600 shadow-sm">
                <Plane className="h-4 w-4 text-white" />
              </div>
              <span className="font-semibold text-viat-text text-sm tracking-wide transition-colors">
                Viáticos
              </span>
            </div>
          )}
          <button
            onClick={() => setCollapsed(!collapsed)}
            className={cn(
              'h-8 w-8 flex items-center justify-center rounded-md text-viat-sidebar-text-muted hover:text-viat-sidebar-text-active hover:bg-viat-sidebar-hover transition-colors',
              collapsed && 'mx-auto'
            )}
            aria-label={collapsed ? 'Expandir sidebar' : 'Colapsar sidebar'}
          >
            {collapsed ? <ChevronRight className="h-4 w-4" /> : <ChevronLeft className="h-4 w-4" />}
          </button>
        </div>

        {/* Vigencia badge */}
        {!collapsed && vigenciaActual && (
          <div className="px-4 py-3 border-b border-viat-sidebar-divider">
            <span className="text-[10px] font-bold uppercase tracking-widest text-viat-sidebar-text-muted">
              Vigencia Fiscal
            </span>
            <div className="mt-1 flex items-center gap-2">
              <span className="h-2 w-2 rounded-full bg-emerald-500" />
              <span className="text-xs font-semibold text-viat-sidebar-text-active">
                {vigenciaActual.anio}
              </span>
            </div>
          </div>
        )}

        {/* Navigation */}
        <nav className="flex-1 py-3 px-2 space-y-1 overflow-y-auto">
          {MENU_ITEMS.map((item) => {
            const isActive = item.path === '/dashboard/viaticos'
              ? location.pathname === '/dashboard/viaticos' || location.pathname === '/dashboard/viaticos/'
              : location.pathname.startsWith(item.path)
            const Icon = item.icon

            return (
              <button
                key={item.path}
                onClick={() => {
                  navigate(item.path)
                  setMobileSidebarOpen(false)
                }}
                className={cn(
                  'flex items-center gap-3 w-full rounded-lg px-3 py-2.5 text-sm font-medium transition-colors',
                  isActive
                    ? 'bg-emerald-100 dark:bg-emerald-900/40 text-emerald-700 dark:text-emerald-300'
                    : 'text-viat-sidebar-text hover:bg-viat-sidebar-hover hover:text-viat-sidebar-text-active',
                  collapsed && 'justify-center px-0'
                )}
                title={collapsed ? item.label : undefined}
              >
                <Icon className="h-4.5 w-4.5 shrink-0" />
                {!collapsed && <span>{item.label}</span>}
              </button>
            )
          })}
        </nav>

        {/* Footer: volver a módulos */}
        <div className="p-3 border-t border-viat-sidebar-divider">
          <button
            onClick={() => navigate('/dashboard')}
            className={cn(
              'flex items-center gap-2 w-full rounded-lg px-3 py-2 text-xs font-medium text-viat-sidebar-text-muted hover:text-viat-sidebar-text-active hover:bg-viat-sidebar-hover transition-colors',
              collapsed && 'justify-center px-0'
            )}
          >
            <ArrowLeft className="h-4 w-4 shrink-0" />
            {!collapsed && <span>Volver a módulos</span>}
          </button>
        </div>
      </aside>

      {/* ── Mobile Sidebar Overlay ────────────────────── */}
      {mobileSidebarOpen && (
        <div
          className="fixed inset-0 bg-black/50 z-50 lg:hidden"
          onClick={() => setMobileSidebarOpen(false)}
        />
      )}
      <aside
        className={cn(
          'fixed inset-y-0 left-0 z-50 w-[260px] flex flex-col border-r border-viat-border bg-viat-sidebar-bg transition-transform duration-300 lg:hidden',
          mobileSidebarOpen ? 'translate-x-0' : '-translate-x-full'
        )}
      >
        <div className="flex items-center justify-between p-4 border-b border-viat-sidebar-divider h-16">
          <div className="flex items-center gap-2.5">
            <div className="h-8 w-8 rounded-lg flex items-center justify-center bg-emerald-600 bg-gradient-to-br from-emerald-500 to-teal-600">
              <Plane className="h-4 w-4 text-white" />
            </div>
            <span className="font-semibold text-viat-text text-sm">Viáticos</span>
          </div>
          <button
            onClick={() => setMobileSidebarOpen(false)}
            className="h-8 w-8 flex items-center justify-center rounded-md text-viat-text-muted hover:text-viat-text transition-colors"
          >
            <X className="h-4 w-4" />
          </button>
        </div>
        <nav className="flex-1 py-3 px-2 space-y-1 overflow-y-auto">
          {MENU_ITEMS.map((item) => {
            const isActive = item.path === '/dashboard/viaticos'
              ? location.pathname === '/dashboard/viaticos' || location.pathname === '/dashboard/viaticos/'
              : location.pathname.startsWith(item.path)
            const Icon = item.icon
            return (
              <button
                key={item.path}
                onClick={() => {
                  navigate(item.path)
                  setMobileSidebarOpen(false)
                }}
                className={cn(
                  'flex items-center gap-3 w-full rounded-lg px-3 py-2.5 text-sm font-medium transition-colors',
                  isActive
                    ? 'bg-emerald-100 dark:bg-emerald-900/40 text-emerald-700 dark:text-emerald-300'
                    : 'text-viat-sidebar-text hover:bg-viat-sidebar-hover hover:text-viat-sidebar-text-active'
                )}
              >
                <Icon className="h-4.5 w-4.5 shrink-0" />
                <span>{item.label}</span>
              </button>
            )
          })}
        </nav>
        <div className="p-3 border-t border-viat-sidebar-divider">
          <button
            onClick={() => navigate('/dashboard')}
            className="flex items-center gap-2 w-full rounded-lg px-3 py-2 text-xs font-medium text-viat-sidebar-text-muted hover:text-viat-sidebar-text-active hover:bg-viat-sidebar-hover transition-colors"
          >
            <ArrowLeft className="h-4 w-4" />
            <span>Volver a módulos</span>
          </button>
        </div>
      </aside>

      {/* ── Main Content ──────────────────────────────── */}
      <main className="flex-1 flex flex-col overflow-hidden">
        {/* Top Bar */}
        <div className="flex h-14 shrink-0 items-center justify-between border-b border-viat-border bg-viat-bg-card px-4 lg:px-6 transition-colors">
          <div className="flex items-center gap-3">
            {/* Mobile menu toggle */}
            <button
              onClick={() => setMobileSidebarOpen(true)}
              className="text-viat-text-secondary hover:text-viat-text lg:hidden transition-colors"
              aria-label="Abrir menú"
            >
              <Menu className="h-5 w-5" />
            </button>

            {/* Breadcrumb */}
            <div className="flex items-center gap-2 text-xs">
              <button
                onClick={() => navigate('/dashboard')}
                className="text-viat-accent-emerald hover:underline font-medium"
              >
                MÓDULOS
              </button>
              <span className="text-viat-text-muted">/</span>
              <span className="text-viat-text-secondary font-medium">VIÁTICOS</span>
              {currentMenuItem && currentMenuItem.label !== 'Dashboard' && (
                <>
                  <span className="text-viat-text-muted">/</span>
                  <span className="text-viat-text font-semibold">{currentMenuItem.label.toUpperCase()}</span>
                </>
              )}
            </div>
          </div>

          <div className="flex items-center gap-3">
            {/* Toggle tema */}
            <button
              onClick={toggleTheme}
              className="p-2 rounded-md hover:bg-viat-bg-inset transition-colors"
              aria-label={isDark ? 'Cambiar a modo claro' : 'Cambiar a modo oscuro'}
            >
              {isDark ? (
                <Sun className="h-4 w-4 text-amber-400" />
              ) : (
                <Moon className="h-4 w-4 text-viat-text-secondary" />
              )}
            </button>

            {/* Vigencia badge */}
            {vigenciaActual && (
              <div className="hidden sm:flex items-center gap-2 border-2 border-emerald-500 dark:border-emerald-400 bg-viat-bg-card px-3 py-1 rounded-md">
                <span className="h-2 w-2 rounded-full bg-emerald-500 dark:bg-emerald-400" />
                <span className="text-[11px] font-bold tracking-widest text-emerald-700 dark:text-emerald-300">
                  VIGENCIA {vigenciaActual.anio}
                </span>
              </div>
            )}
          </div>
        </div>

        {/* Content Scroll Area */}
        <div className="flex-1 overflow-auto">
          <div className="p-6">
            {children ?? <Outlet />}
          </div>
        </div>
      </main>
    </div>
  )
}
