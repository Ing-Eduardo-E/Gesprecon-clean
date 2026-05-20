import React, { useState, useEffect, useCallback, useRef, memo } from 'react'
import { useNavigate } from 'react-router-dom'
import './ModuleSelector.css'
import {
  Calculator,
  Wallet,
  BookOpen,
  FileText,
  ShoppingCart,
  BarChart3,
  Users,
  Settings,
  ArrowRight,
  Package,
  Receipt,
  UserPlus,
  FileCheck,
  Bell,
  User,
  LogOut,
  ChevronDown,
  Building2,
  Contact2,
  Percent,
  Plane,
  Sun,
  Moon,
} from 'lucide-react'
import { useTheme } from '@/contexts/ThemeContext'
import { useAuth } from '@/modules/autenticacion'
import { useVigenciaContext } from '@/contexts/VigenciaContextDefinition'
import { SeleccionVigenciaModal } from '@/modules/presupuestal/vigencias/components/SeleccionVigenciaModal'
import { useUserProfile, UserProfileWrapper } from '@/components/shared'
import { cn } from '@/lib/theme'
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuItem,
  DropdownMenuLabel,
  DropdownMenuSeparator,
  DropdownMenuTrigger,
} from '@/components/ui/dropdown-menu'
import type { Module, ActivityItem } from './types'

// ── Module Definitions ────────────────────────────────────────

const modules: Module[] = [
  {
    id: 'presupuesto',
    name: 'Presupuesto',
    description: 'CDP, RP, gestión de gastos y apropiaciones presupuestales.',
    icon: 'Calculator',
    color: '#FFD600',
    path: '/dashboard/presupuestal',
    enabled: true,
  },
  {
    id: 'nomina',
    name: 'Nómina',
    description: 'Liquidación de nómina, parafiscales y seguridad social.',
    icon: 'Wallet',
    color: '#38BDF8',
    path: '/dashboard/nomina',
    enabled: true,
  },
  {
    id: 'beneficiarios',
    name: 'Beneficiarios',
    description: 'Empleados, contratistas, proveedores y terceros de la entidad.',
    icon: 'Contact2',
    color: '#F97316',
    path: '/dashboard/beneficiarios',
    enabled: true,
  },
  {
    id: 'contabilidad',
    name: 'Contabilidad',
    description: 'Libros oficiales, balances y gestión financiera integral.',
    icon: 'BookOpen',
    color: '#A78BFA',
    path: '/dashboard/contabilidad',
    enabled: true,
  },
  {
    id: 'contratacion',
    name: 'Contratación',
    description: 'Supervisión contractual, interventoría y archivo digital.',
    icon: 'FileText',
    color: '#4ADE80',
    path: '/dashboard/contratacion/contratos',
    enabled: true,
  },
  {
    id: 'comercial',
    name: 'Comercial',
    description: 'Facturación electrónica, cartera y servicios.',
    icon: 'ShoppingCart',
    color: '#FF6B35',
    path: '/dashboard/comercial',
    enabled: true,
  },
  {
    id: 'reportes',
    name: 'Reportes',
    description: "Informes de gestión, KPI's y análisis de datos.",
    icon: 'BarChart3',
    color: '#4ADE80',
    path: '/dashboard/reportes',
    enabled: true,
  },
  {
    id: 'usuarios',
    name: 'Usuarios',
    description: 'Administración de roles, permisos y auditoría.',
    icon: 'Users',
    color: '#38BDF8',
    path: '/dashboard/usuarios',
    enabled: true,
  },
  {
    id: 'centros-costos',
    name: 'Centros de Costos',
    description: 'Distribución presupuestal por centros de servicio (EICE: ACU, ALC, ASE).',
    icon: 'Percent',
    color: '#10B981',
    path: '/dashboard/centros-costos',
    enabled: true,
  },
  {
    id: 'configuracion',
    name: 'Configuración',
    description: 'Parámetros generales del sistema y mantenimiento.',
    icon: 'Settings',
    color: '#6B6B6B',
    path: '/dashboard/configuracion',
    enabled: true,
  },
  {
    id: 'viaticos',
    name: 'Viáticos',
    description: 'Comisiones de servicio, viáticos y legalización de gastos de viaje.',
    icon: 'Plane',
    color: '#059669',
    path: '/dashboard/viaticos',
    enabled: true,
  },
]

const MODULE_CODES: Record<string, string> = {
  presupuesto: '[MOD:PRES]',
  nomina: '[MOD:NOM]',
  beneficiarios: '[MOD:BEN]',
  contabilidad: '[MOD:CONT]',
  contratacion: '[MOD:CTRA]',
  comercial: '[MOD:COME]',
  reportes: '[MOD:RPT]',
  usuarios: '[MOD:USR]',
  'centros-costos': '[MOD:CCC]',
  configuracion: '[MOD:CFG]',
  viaticos: '[MOD:VIAT]',
}

const recentActivity: ActivityItem[] = [
  {
    id: '1',
    title: 'CDP Creado',
    description: 'Certificado #2024-001',
    icon: 'Package',
    color: '#FFD600',
    time: '10 min',
    badge: { text: '$2.5M', color: '#4ADE80' },
  },
  {
    id: '2',
    title: 'Factura Emitida',
    description: 'FV-2024-123 procesada',
    icon: 'Receipt',
    color: '#A78BFA',
    time: '2 horas',
    badge: { text: 'Pendiente', color: '#FF6B35' },
  },
  {
    id: '3',
    title: 'Usuario Nuevo',
    description: 'Carlos Rivera registrado',
    icon: 'UserPlus',
    color: '#FF6B35',
    time: '5 horas',
    badge: { text: 'Auditoría', color: '#6B6B6B' },
  },
  {
    id: '4',
    title: 'Contrato Firmado',
    description: 'Contrato CPS-2025-050',
    icon: 'FileCheck',
    color: '#4ADE80',
    time: '1 día',
  },
]

const iconComponents: Record<string, React.ComponentType<any>> = {
  Calculator,
  Wallet,
  BookOpen,
  FileText,
  ShoppingCart,
  BarChart3,
  Users,
  Settings,
  Package,
  Receipt,
  UserPlus,
  FileCheck,
  Contact2,
  Percent,
  Plane,
}

// ── Extracted Sub-Components (fix React Rules of Hooks) ──────

interface ModuleCardProps {
  module: Module
  code: string
  onModuleClick: (module: Module) => void
}

const ModuleCard = memo<ModuleCardProps>(function ModuleCard({ module, code, onModuleClick }) {
  const buttonRef = useRef<HTMLButtonElement>(null)
  const Icon = iconComponents[module.icon]

  useEffect(() => {
    if (buttonRef.current) {
      buttonRef.current.style.setProperty('--module-color', module.color)
    }
  }, [module.color])

  const isComercial = module.id === 'comercial'

  return (
    <button
      ref={buttonRef}
      onClick={() => onModuleClick(module)}
      disabled={!module.enabled}
      aria-label={`Acceder al módulo de ${module.name}`}
      className={cn(
        "bg-pres-bg-card border border-pres-border rounded-lg group flex flex-col p-5 text-left transition-all hover:border-pres-border-subtle hover:shadow-md disabled:cursor-not-allowed disabled:opacity-50 border-t-[3px] module-card",
        isComercial && "bg-comercial-bg border-comercial-border hover:border-comercial-accent-cyan hover:shadow-comercial-accent-cyan/20"
      )}
    >
      <div className="mb-4 flex items-center justify-between">
        <span className={cn("pres-code module-code", isComercial && "text-comercial-accent-cyan opacity-80 font-bold")}>{code}</span>
        <div className={cn(
          "flex h-12 w-12 items-center justify-center rounded-lg bg-pres-border border border-slate-300 dark:border-slate-600 transition-colors",
          isComercial && "bg-comercial-bg-deep border-comercial-border-subtle shadow-sm"
        )}>
          {Icon && <Icon className={cn("h-6 w-6 text-slate-700 dark:text-slate-200", isComercial && "text-comercial-accent-cyan dark:text-comercial-accent-cyan")} strokeWidth={2.5} />}
        </div>
      </div>
      <h3 className={cn("pres-value mb-1.5 text-base tracking-wider text-pres-text transition-colors", isComercial && "text-comercial-text font-black")}>
        {module.name.toUpperCase()}
      </h3>
      <p className={cn("pres-code mb-4 flex-1 text-[14px] leading-relaxed text-pres-text-secondary transition-colors", isComercial && "text-comercial-text-secondary")}>
        {module.description}
      </p>
      <div className="flex items-center gap-1.5 opacity-0 transition-opacity group-hover:opacity-100">
        <span className={cn("text-[10px] font-bold tracking-widest module-action-text transition-colors", isComercial && "text-comercial-accent-cyan")}>
          ACCEDER
        </span>
        <ArrowRight className={cn("h-3 w-3 module-action-icon transition-colors", isComercial && "text-comercial-accent-cyan")} />
      </div>
    </button>
  )
})

interface ActivityBadgeProps {
  text: string
  color: string
}

const ActivityBadge = memo<ActivityBadgeProps>(function ActivityBadge({ text, color }) {
  const badgeRef = useRef<HTMLSpanElement>(null)

  useEffect(() => {
    if (badgeRef.current) {
      badgeRef.current.style.setProperty('--badge-color', color)
    }
  }, [color])

  return (
    <span
      ref={badgeRef}
      className="mt-1.5 inline-block px-2 py-0.5 text-[8px] font-bold tracking-widest text-pres-text activity-badge"
    >
      {text}
    </span>
  )
})

interface ActivityCardProps {
  item: ActivityItem
}

const ActivityCard = memo<ActivityCardProps>(function ActivityCard({ item }) {
  const itemRef = useRef<HTMLDivElement>(null)
  const Icon = iconComponents[item.icon]

  useEffect(() => {
    if (itemRef.current) {
      itemRef.current.style.setProperty('--item-color', item.color)
    }
  }, [item.color])

  return (
    <div
      ref={itemRef}
      className="bg-pres-bg-inset hover:bg-slate-100 dark:hover:bg-slate-700 rounded transition-all group flex cursor-pointer items-start gap-3 px-4 py-3 border-l-4 activity-item"
    >
      <div className="mt-0.5 flex h-9 w-9 shrink-0 items-center justify-center rounded-lg bg-pres-border border border-slate-300 dark:border-slate-600 transition-colors">
        {Icon && <Icon className="h-4 w-4 text-slate-700 dark:text-slate-200" strokeWidth={2.5} />}
      </div>
      <div className="min-w-0 flex-1">
        <div className="flex items-start justify-between">
          <span className="pres-subtitle text-pres-text transition-colors">
            {item.title}
          </span>
          <span className="pres-code text-pres-text-secondary transition-colors">
            {item.time}
          </span>
        </div>
        <p className="pres-code mt-0.5 text-pres-text-secondary transition-colors">
          {item.description}
        </p>
        {item.badge && <ActivityBadge text={item.badge.text} color={item.badge.color} />}
      </div>
    </div>
  )
})

// ── Component ─────────────────────────────────────────────────

export const ModuleSelector: React.FC = () => {
  const navigate = useNavigate()
  const { user, logout } = useAuth()
  const { resolvedTheme, toggleTheme } = useTheme()
  const isDark = resolvedTheme === 'dark'
  const [showVigenciaModal, setShowVigenciaModal] = useState(false)
  const { currentView, showProfile, showSettings, closeProfile } =
    useUserProfile()

  // Llamar siempre al hook (no dentro de try-catch)
  // Si el contexto no está disponible, useVigenciaContext lanzará error, lo cual es correcto
  const vigenciaContext = useVigenciaContext()

  const isSuperAdmin = user?.rol?.codigo === 'SUPERADMIN'
  const isEICE = (user?.empresa as { tipo?: string } | undefined)?.tipo === 'EICE'

  useEffect(() => {
    if (
      !isSuperAdmin &&
      vigenciaContext &&
      !vigenciaContext.vigenciaActual &&
      !vigenciaContext.loading
    ) {
      setShowVigenciaModal(true)
    } else if (vigenciaContext?.vigenciaActual) {
      setShowVigenciaModal(false)
    }
  }, [isSuperAdmin, vigenciaContext])

  const handleVigenciaSeleccionada = useCallback((_anio: number) => {
    setShowVigenciaModal(false)
  }, [])

  const handleModuleClick = useCallback((module: Module) => {
    if (module.enabled) {
      navigate(module.path)
    }
  }, [navigate])

  const handleLogout = useCallback(async () => {
    await logout()
    navigate('/')
  }, [logout, navigate])

  const getUserInitials = useCallback(() => {
    if (!user) return 'U'
    const names = user.first_name?.split(' ') || []
    const lastNames = user.last_name?.split(' ') || []
    const initials = `${names[0]?.[0] || ''}${lastNames[0]?.[0] || ''}`
    return initials.toUpperCase() || 'U'
  }, [user])

  return (
    <UserProfileWrapper currentView={currentView} onClose={closeProfile}>
      <SeleccionVigenciaModal
        open={showVigenciaModal}
        onVigenciaSeleccionada={handleVigenciaSeleccionada}
      />
      <div className="min-h-screen bg-pres-bg transition-colors">
        {/* ── Header Bar ─────────────────────────────────── */}
        <header className="sticky top-0 z-50 border-b-[3px] border-pres-border bg-pres-bg-card transition-colors">
          {/* Yellow accent line */}
          <div className="h-[3px] w-full bg-yellow-400 dark:bg-yellow-500 transition-colors" />

          <div className="mx-auto flex h-14 max-w-[1600px] items-center justify-between px-6 lg:px-10">
            {/* Left: Logo + System Code */}
            <div className="flex items-center gap-5">
              <div className="flex items-center gap-3">
                <div className="flex h-9 w-9 items-center justify-center bg-yellow-400 dark:bg-yellow-500 transition-colors">
                  <BarChart3 className="h-5 w-5 text-slate-900 dark:text-slate-950" />
                </div>
                <div className="flex flex-col">
                  <span className="text-sm font-bold tracking-widest text-pres-text transition-colors">
                    GESPRECON
                  </span>
                  <span className="pres-code text-pres-text-secondary transition-colors">
                    SISTEMA DE GESTIÓN PRESUPUESTAL
                  </span>
                </div>
              </div>

              {/* Vigencia Badge */}
              <div className="hidden items-center gap-2 lg:flex">
                <span className="pres-code text-green-500 dark:text-green-400 transition-colors">●</span>
                <span className="pres-code text-green-600 dark:text-green-400 transition-colors">
                  VIGENCIA 2025 ACTIVA
                </span>
              </div>
            </div>

            {/* Right: Actions */}
            <div className="flex items-center gap-4">
              {/* Toggle tema claro/oscuro */}
              <button
                onClick={toggleTheme}
                className="p-2 transition-colors hover:bg-pres-bg-inset rounded"
                aria-label={isDark ? 'Cambiar a modo claro' : 'Cambiar a modo oscuro'}
                title={isDark ? 'Modo claro' : 'Modo oscuro'}
              >
                {isDark ? (
                  <Sun className="h-4 w-4 text-yellow-400 transition-colors" />
                ) : (
                  <Moon className="h-4 w-4 text-pres-text-secondary transition-colors" />
                )}
              </button>

              {/* Empresa */}
              {user?.empresa && (
                <div className="hidden items-center gap-2 lg:flex">
                  <Building2 className="h-3.5 w-3.5 text-pres-text-secondary transition-colors" />
                  <span className="pres-code text-pres-text-secondary transition-colors">
                    {user.empresa.nombre}
                  </span>
                </div>
              )}

              {/* Notifications */}
              <DropdownMenu>
                <DropdownMenuTrigger asChild>
                  <button
                    className="relative p-2 transition-colors hover:bg-pres-bg-inset rounded"
                    aria-label="Notificaciones (3 nuevas)"
                  >
                    <Bell className="h-4 w-4 text-pres-text-secondary transition-colors" />
                    <span className="absolute -right-0.5 -top-0.5 flex h-4 w-4 items-center justify-center bg-orange-500 dark:bg-orange-600 text-[8px] font-bold text-white rounded-full transition-colors">
                      3
                    </span>
                  </button>
                </DropdownMenuTrigger>
                <DropdownMenuContent
                  align="end"
                  className="w-80 border-pres-border bg-pres-bg-card transition-colors"
                >
                  <DropdownMenuLabel className="pres-title text-pres-text">
                    Notificaciones
                  </DropdownMenuLabel>
                  <DropdownMenuSeparator className="bg-pres-border" />
                  <DropdownMenuItem className="text-pres-text hover:bg-pres-bg-inset focus:bg-pres-bg-inset transition-colors">
                    <div className="flex w-full flex-col">
                      <p className="pres-subtitle text-pres-text">
                        Nueva actualización disponible
                      </p>
                      <p className="pres-code text-pres-text-secondary mt-1">Hace 5 minutos</p>
                    </div>
                  </DropdownMenuItem>
                  <DropdownMenuItem className="text-pres-text hover:bg-pres-bg-inset focus:bg-pres-bg-inset transition-colors">
                    <div className="flex w-full flex-col">
                      <p className="pres-subtitle text-pres-text">
                        CDP #2025-001 aprobado
                      </p>
                      <p className="pres-code text-pres-text-secondary mt-1">Hace 1 hora</p>
                    </div>
                  </DropdownMenuItem>
                  <DropdownMenuItem className="text-pres-text hover:bg-pres-bg-inset focus:bg-pres-bg-inset transition-colors">
                    <div className="flex w-full flex-col">
                      <p className="pres-subtitle text-pres-text">
                        Nuevo usuario registrado
                      </p>
                      <p className="pres-code text-pres-text-secondary mt-1">Hace 3 horas</p>
                    </div>
                  </DropdownMenuItem>
                </DropdownMenuContent>
              </DropdownMenu>

              {/* User Menu */}
              <DropdownMenu>
                <DropdownMenuTrigger asChild>
                  <button className="flex items-center gap-3 border-l-2 border-pres-border pl-4 transition-all hover:opacity-80">
                    <div className="hidden text-right sm:block">
                      <p className="text-xs font-bold tracking-wider text-pres-text transition-colors">
                        {user?.first_name || 'Usuario'}{' '}
                        {user?.last_name || ''}
                      </p>
                      <p className="pres-code text-pres-text-secondary transition-colors">
                        {user?.rol?.nombre || 'Usuario'}
                      </p>
                    </div>
                    <div className="flex h-9 w-9 items-center justify-center bg-yellow-400 dark:bg-yellow-500 transition-colors rounded">
                      <span className="text-xs font-bold text-slate-900 dark:text-slate-950">
                        {getUserInitials()}
                      </span>
                    </div>
                    <ChevronDown className="hidden h-3 w-3 text-pres-text-secondary transition-colors sm:block" />
                  </button>
                </DropdownMenuTrigger>
                <DropdownMenuContent
                  align="end"
                  className="w-56 border-pres-border bg-pres-bg-card transition-colors"
                >
                  <DropdownMenuLabel className="pres-title text-pres-text">
                    Mi Cuenta
                  </DropdownMenuLabel>
                  <DropdownMenuSeparator className="bg-pres-border" />
                  <DropdownMenuItem
                    onClick={showProfile}
                    className="cursor-pointer text-pres-text hover:bg-pres-bg-inset focus:bg-pres-bg-inset transition-colors"
                  >
                    <User className="mr-2 h-4 w-4 text-yellow-500 dark:text-yellow-400" />
                    <span>Perfil</span>
                  </DropdownMenuItem>
                  <DropdownMenuItem
                    onClick={showSettings}
                    className="cursor-pointer text-pres-text hover:bg-pres-bg-inset focus:bg-pres-bg-inset transition-colors"
                  >
                    <Settings className="mr-2 h-4 w-4 text-yellow-500 dark:text-yellow-400" />
                    <span>Configuración</span>
                  </DropdownMenuItem>
                  <DropdownMenuSeparator className="bg-pres-border" />
                  <DropdownMenuItem
                    onClick={handleLogout}
                    className="cursor-pointer text-red-600 dark:text-red-400 hover:bg-red-50 dark:hover:bg-red-900/20 focus:bg-red-50 dark:focus:bg-red-900/20 transition-colors"
                  >
                    <LogOut className="mr-2 h-4 w-4" />
                    <span>Cerrar Sesión</span>
                  </DropdownMenuItem>
                </DropdownMenuContent>
              </DropdownMenu>
            </div>
          </div>
        </header>

        {/* ── Main Content ───────────────────────────────── */}
        <main className="mx-auto max-w-[1600px] px-6 pb-10 pt-8 lg:px-10">
          {/* Page Header */}
          <div className="mb-8">
            <span className="pres-code text-yellow-500 dark:text-yellow-400 transition-colors">
              [SYSTEM:GESPRECON]
            </span>
            <h2 className="pres-value mt-2 text-2xl tracking-wider text-pres-text transition-colors">
              MÓDULOS DEL SISTEMA
            </h2>
            <p className="pres-description mt-1 text-pres-text-secondary transition-colors">
              Selecciona un módulo para acceder a sus funcionalidades
            </p>
          </div>

          <div className="flex flex-col gap-8 lg:flex-row">
            {/* ── Modules Grid ──────────────────────────── */}
            <div className="min-w-0 flex-1">
              <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-4">
                {modules
                  .filter((m) => m.id !== 'centros-costos' || isEICE)
                  .map((module) => (
                  <ModuleCard
                    key={module.id}
                    module={module}
                    code={MODULE_CODES[module.id] || '[MOD:???]'}
                    onModuleClick={handleModuleClick}
                  />
                ))}
              </div>
            </div>

            {/* ── Sidebar ───────────────────────────────── */}
            <aside className="w-full shrink-0 space-y-4 lg:w-80 xl:w-96">
              {/* Recent Activity Panel */}
              <div className="bg-pres-bg-card border border-pres-border rounded-lg transition-colors" data-slot="card">
                <div className="flex items-center p-4 border-b border-pres-border transition-colors justify-between" data-slot="card-header">
                  <div className="flex items-center gap-3">
                    <span className="pres-code text-yellow-500 dark:text-yellow-400 transition-colors">
                      [LOG:RECENT]
                    </span>
                    <span className="pres-title text-pres-text transition-colors">ACTIVIDAD RECIENTE</span>
                  </div>
                  <button className="flex items-center gap-1 transition-colors hover:opacity-80" aria-label="Ver toda la actividad">
                    <span className="pres-code text-yellow-500 dark:text-yellow-400 transition-colors">
                      VER TODO
                    </span>
                    <ArrowRight className="h-3 w-3 text-yellow-500 dark:text-yellow-400 transition-colors" />
                  </button>
                </div>

                <div className="flex flex-col gap-2 p-4" data-slot="card-content">
                  {recentActivity.map((item) => (
                    <ActivityCard key={item.id} item={item} />
                  ))}
                </div>
              </div>

              {/* Metrics */}
              <div className="grid grid-cols-2 gap-4">
                <div className="bg-pres-bg-card border border-pres-border rounded-lg p-5 text-center transition-colors" data-slot="card">
                  <span className="pres-code text-green-500 dark:text-green-400 transition-colors">
                    [KPI:001]
                  </span>
                  <span className="mt-2 block text-2xl font-bold text-green-600 dark:text-green-400 transition-colors">
                    98%
                  </span>
                  <span className="pres-code mt-1 block text-pres-text-secondary transition-colors">
                    EJECUCIÓN PRESUPUESTAL
                  </span>
                </div>
                <div className="bg-pres-bg-card border border-pres-border rounded-lg p-5 text-center transition-colors" data-slot="card">
                  <span className="pres-code text-blue-500 dark:text-blue-400 transition-colors">
                    [KPI:002]
                  </span>
                  <span className="mt-2 block text-2xl font-bold text-blue-600 dark:text-blue-400 transition-colors">
                    12
                  </span>
                  <span className="pres-code mt-1 block text-pres-text-secondary transition-colors">
                    TAREAS PENDIENTES
                  </span>
                </div>
              </div>

              {/* System Status */}
              <div className="bg-pres-bg-inset flex items-center justify-between border-2 border-pres-border rounded px-4 py-3 transition-colors">
                <span className="pres-code flex items-center gap-2 text-pres-text-secondary transition-colors">
                  <span className="relative flex h-3 w-3">
                    <span className="animate-ping absolute inline-flex h-full w-full rounded-full bg-green-400 opacity-75"></span>
                    <span className="relative inline-flex rounded-full h-3 w-3 bg-green-500 dark:bg-green-400"></span>
                  </span>
                  SERVIDOR EN LÍNEA
                </span>
                <span className="pres-code text-pres-text-secondary transition-colors">v3.4.0</span>
              </div>
            </aside>
          </div>
        </main>
      </div>
    </UserProfileWrapper>
  )
}
