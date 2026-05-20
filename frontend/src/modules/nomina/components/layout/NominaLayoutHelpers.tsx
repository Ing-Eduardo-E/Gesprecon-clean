/**
 * Layout principal del módulo de Nómina
 *
 * Características:
 * - Sidebar colapsible con navegación
 * - Tema: Azul/Índigo (diferente al módulo presupuestal)
 * - Soporte Light/Dark mode
 * - Selector de vigencia fiscal
 */

import { useState, useEffect } from 'react';
import { Outlet, NavLink, useNavigate, useLocation } from 'react-router-dom';
import {
  LayoutDashboard,
  Users,
  FileText,
  AlertTriangle,
  Grid3X3,
  FileSpreadsheet,
  RotateCcw,
  Calculator,
  Settings,
  Layers,
  PieChart,
  History,
  ChevronLeft,
  Menu,
  ChevronRight,
  LogOut,
  Building2,
  Send,
} from 'lucide-react';
import { Button } from '@/components/ui/button';
import { Badge } from '@/components/ui/badge';
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from '@/components/ui/select';
import { Avatar, AvatarFallback } from '@/components/ui/avatar';
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuItem,
  DropdownMenuSeparator,
  DropdownMenuTrigger,
} from '@/components/ui/dropdown-menu';
import { nominaColors } from '../../styles/nomina-classes';
import { useTheme } from '@/contexts/ThemeContext';
import { cn } from '@/lib/utils';
import { useAuth } from '@/modules/autenticacion/hooks/useAuth';
import { useVigenciaContext } from '@/contexts/VigenciaContextDefinition';

// ============================================================================
// Tipos
// ============================================================================

interface MenuItem {
  icon: React.ElementType;
  label: string;
  path: string;
  badge?: string | number;
  description?: string;
  eiceOnly?: boolean;
}

interface Vigencia {
  id: number;
  anio: number;
  estado: string;
}

// ============================================================================
// Configuración del menú
// ============================================================================

const MENU_ITEMS: MenuItem[] = [
  { icon: LayoutDashboard, label: 'Dashboard', path: '/dashboard/nomina' },
  { icon: Users, label: 'Empleados', path: '/dashboard/nomina/empleados', description: 'Gestión de talento humano' },
  { icon: FileText, label: 'Nómina', path: '/dashboard/nomina/liquidacion', description: 'Liquidación de nómina' },
  { icon: AlertTriangle, label: 'Novedades', path: '/dashboard/nomina/novedades', description: 'Ausencias, horas extra, etc.' },
  { icon: Grid3X3, label: 'Generar PILA', path: '/dashboard/nomina/pila', description: 'Novedades, aportes y archivo plano' },
  { icon: FileSpreadsheet, label: 'Planillas N', path: '/dashboard/nomina/planillas', description: 'Planillas de aportes' },
  { icon: RotateCcw, label: 'Prestaciones', path: '/dashboard/nomina/prestaciones', description: 'Liquidación de prestaciones' },
  { icon: History, label: 'Retroactivos', path: '/dashboard/nomina/retroactivos', description: 'Cálculo y pago de retroactivos' },
  { icon: Send, label: 'Nómina DIAN', path: '/dashboard/nomina/electronica', description: 'Nómina electrónica DIAN' },
  { icon: Calculator, label: 'Simulador PILA', path: '/dashboard/nomina/simulador', description: 'Proyección de costos' },
  { icon: Layers, label: 'Rubros Nómina', path: '/dashboard/nomina/configuracion-rubros', description: 'Rubros presupuestales' },
  { icon: PieChart, label: 'Prorrateo CC', path: '/dashboard/nomina/prorrateo-cc', description: 'Distribución costos EICE', eiceOnly: true },
  { icon: Settings, label: 'Configuración', path: '/dashboard/nomina/configuracion', description: 'Ajustes del módulo' },
];

const SIDEBAR_WIDTH_KEY = 'nomina-sidebar-width';
const SIDEBAR_COLLAPSED_KEY = 'nomina-sidebar-collapsed';

// ============================================================================
// Componente Sidebar
// ============================================================================

function Sidebar({
  collapsed,
  onToggleCollapse,
  onResize,
  currentPath,
  vigencias,
  currentVigencia,
  onVigenciaChange,
}: {
  collapsed: boolean;
  onToggleCollapse: () => void;
  onResize: (width: number) => void;
  currentPath: string;
  vigencias?: Vigencia[];
  currentVigencia: string;
  onVigenciaChange: (value: string) => void;
}) {
  const { resolvedTheme } = useTheme();
  const isDark = resolvedTheme === 'dark';
  const [isResizing, setIsResizing] = useState(false);
  const sidebarRef = useState<HTMLDivElement>(null)[0];
  const { user } = useAuth();
  const isEICE = user?.empresa?.tipo === 'EICE';

  const handleMouseDown = (e: React.MouseEvent) => {
    if (collapsed) return;
    setIsResizing(true);
  };

  useEffect(() => {
    const handleMouseMove = (e: MouseEvent) => {
      if (!isResizing || !sidebarRef.current) return;
      const sidebarRect = sidebarRef.current.getBoundingClientRect();
      const newWidth = e.clientX - sidebarRect.left;
      if (newWidth >= 200 && newWidth <= 400) {
        onResize(newWidth);
      }
    };

    const handleMouseUp = () => {
      setIsResizing(false);
    };

    if (isResizing) {
      document.addEventListener('mousemove', handleMouseMove);
      document.addEventListener('mouseup', handleMouseUp);
      document.body.style.cursor = 'col-resize';
      document.body.style.userSelect = 'none';
    } else {
      document.body.style.cursor = '';
      document.body.style.userSelect = '';
    }

    return () => {
      document.removeEventListener('mousemove', handleMouseMove);
      document.removeEventListener('mouseup', handleMouseUp);
    };
  }, [isResizing]);

  return (
    <aside
      ref={sidebarRef}
      className={cn(
        'flex flex-col border-r transition-all duration-300',
        nominaColors.sidebar.bg,
        nominaColors.sidebar.border,
        !collapsed && 'w-[280px]',
      )}
    >
      {/* Header del Sidebar */}
      <div className="flex items-center justify-between p-4 border-b border-border">
        {!collapsed && (
          <div className="flex items-center gap-2">
            <div
              className={cn(
                'h-8 w-8 rounded-lg flex items-center justify-center',
                'bg-gradient-to-br from-[#B87333] to-[#D97706]',
              )}
            >
              <Users className="h-4 w-4 text-white" />
            </div>
            <span className="font-semibold text-foreground">Nómina</span>
          </div>
        )}
        <Button
          variant="ghost"
          size="icon"
          onClick={onToggleCollapse}
          className={cn('h-8 w-8', nominaColors.sidebar.inactive)}
        >
          {collapsed ? (
            <Menu className="h-4 w-4" />
          ) : (
            <ChevronLeft className="h-4 w-4" />
          )}
        </Button>
      </div>

      {/* Selector de Vigencia */}
      {!collapsed && (
        <div className="p-4 border-b border-border">
          <label className="text-[10px] font-bold text-muted-foreground mb-2 block uppercase tracking-wider">
            Vigencia Fiscal
          </label>
          <Select value={currentVigencia} onValueChange={onVigenciaChange}>
            <SelectTrigger
              className={cn(
                'h-8 text-xs',
                'bg-slate-50 dark:bg-slate-800/50 border-slate-200 dark:border-slate-700',
              )}
            >
              <SelectValue placeholder="Seleccionar..." />
            </SelectTrigger>
            <SelectContent>
              {!vigencias || vigencias.length === 0 ? (
                <SelectItem value="2025">2025</SelectItem>
              ) : (
                vigencias.map((v) => (
                  <SelectItem key={v.id} value={v.anio.toString()}>
                    {v.anio}{' '}
                    {v.estado === 'CERRADA' && (
                      <span className="text-muted-foreground ml-1">(Cerrada)</span>
                    )}
                  </SelectItem>
                ))
              )}
            </SelectContent>
          </Select>
        </div>
      )}

      {/* Menú de navegación */}
      <nav className="flex-1 overflow-y-auto p-2">
        <ul className="space-y-1">
          {MENU_ITEMS.filter(item => !item.eiceOnly || isEICE).map((item) => {
            const isActive = currentPath === item.path;
            return (
              <li key={item.path}>
                <NavLink
                  to={item.path}
                  end={item.path === '/dashboard/nomina'}
                  className={({ isActive: isItemActive }) =>
                    cn(
                      'flex items-center gap-3 px-3 py-2.5 rounded-lg transition-all duration-200',
                      'group',
                      isItemActive
                        ? cn(nominaColors.sidebar.active, 'bg-[#FDF8F5] dark:bg-[#3D3029]')
                        : cn(
                            nominaColors.sidebar.inactive,
                            nominaColors.sidebar.hover,
                          ),
                    )
                  }
                  title={collapsed ? item.label : undefined}
                >
                  <item.icon
                    className={cn(
                      'h-5 w-5 flex-shrink-0 transition-colors',
                      isActive ? 'text-[#B87333] dark:text-[#E8C89E]' : 'text-nomina-sidebar-text',
                    )}
                  />
                  {!collapsed && (
                    <div className="flex-1 min-w-0">
                      <div className="flex items-center justify-between">
                        <span className="font-medium truncate">{item.label}</span>
                        {item.badge && (
                          <Badge
                            variant="secondary"
                            className="text-[10px] h-4 px-1"
                          >
                            {item.badge}
                          </Badge>
                        )}
                      </div>
                    </div>
                  )}
                  {isActive && !collapsed && (
                    <ChevronRight className="h-4 w-4 text-[#B87333] dark:text-[#D97706] flex-shrink-0 ml-auto" />
                  )}
                </NavLink>
              </li>
            );
          })}
        </ul>
      </nav>

      {/* Footer del Sidebar */}
      <div className="p-2 border-t border-border">
        <Button
          variant="ghost"
          className={cn(
            'w-full justify-start gap-2',
            nominaColors.sidebar.inactive,
            nominaColors.sidebar.hover,
          )}
          onClick={() => window.location.href = '/dashboard'}
        >
          <Building2 className="h-4 w-4" />
          {!collapsed && <span>Volver a Módulos</span>}
        </Button>
      </div>

      {/* Handle de redimensión */}
      {!collapsed && (
        <div
          onMouseDown={handleMouseDown}
          className={cn(
            'absolute top-0 right-0 w-1 h-full cursor-col-resize z-10',
            'hover:bg-blue-300 dark:hover:bg-blue-700',
            'transition-colors',
          )}
        />
      )}
    </aside>
  );
}

// ============================================================================
// Componente Header del Layout
// ============================================================================

interface LayoutHeaderProps {
  menuItem?: MenuItem;
  onToggleMobileSidebar: () => void;
}

function LayoutHeader({ menuItem, onToggleMobileSidebar }: LayoutHeaderProps) {
  const navigate = useNavigate();
  const { resolvedTheme, toggleTheme } = useTheme();
  const isDark = resolvedTheme === 'dark';
  const { user, logout } = useAuth();

  const getUserInitials = () => {
    if (!user) return 'U';
    const first = user.first_name?.[0] || '';
    const last = user.last_name?.[0] || '';
    return (first + last).toUpperCase() || 'U';
  };

  const getFullName = () => {
    if (!user) return 'Usuario';
    const name = `${user.first_name || ''} ${user.last_name || ''}`.trim();
    return name || user.email || 'Usuario';
  };

  const handleLogout = async () => {
    await logout();
    navigate('/');
  };

  return (
    <header
      className={cn(
        'flex items-center justify-between px-4 py-3 border-b',
        'bg-white dark:bg-slate-900',
        'border-slate-200 dark:border-slate-700',
        'h-16',
      )}
    >
      {/* Botón toggle sidebar móvil */}
      <Button
        variant="ghost"
        size="icon"
        onClick={onToggleMobileSidebar}
        className="lg:hidden"
      >
        <Menu className="h-5 w-5" />
      </Button>

      {/* Título de la página */}
      <div className="flex items-center gap-3">
        {menuItem?.icon && (
          <div
            className={cn(
              'h-8 w-8 rounded-lg flex items-center justify-center',
              'bg-[#FDF8F5] dark:bg-[#3D3029]',
            )}
          >
            <menuItem.icon className="h-4 w-4 text-[#B87333] dark:text-[#E8C89E]" />
          </div>
        )}
        <div>
          <h1 className="text-lg font-semibold text-foreground">
            {menuItem?.label || 'Nómina'}
          </h1>
          {menuItem?.description && (
            <p className="text-xs text-muted-foreground">
              {menuItem.description}
            </p>
          )}
        </div>
      </div>

      {/* Acciones del header */}
      <div className="flex items-center gap-2">
        {/* Toggle tema */}
        <Button
          variant="ghost"
          size="icon"
          onClick={toggleTheme}
          className={nominaColors.sidebar.inactive}
          title={isDark ? 'Modo claro' : 'Modo oscuro'}
        >
          {isDark ? (
            <svg className="h-5 w-5" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
              <circle cx="12" cy="12" r="5" />
              <path d="M12 1v2M12 21v2M4.22 4.22l1.42 1.42M18.36 18.36l1.42 1.42M1 12h2M21 12h2M4.22 19.78l1.42-1.42M18.36 5.64l1.42-1.42" />
            </svg>
          ) : (
            <svg className="h-5 w-5" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
              <path d="M21 12.79A9 9 0 1111.21 3 7 7 0 0021 12.79z" />
              <path d="M12 7a5 5 0 11-5 5 5 5 0 015-5z" />
            </svg>
          )}
        </Button>

        {/* Menú de usuario */}
        <DropdownMenu>
          <DropdownMenuTrigger asChild>
            <Button variant="ghost" className="gap-2 h-9 px-2">
              <Avatar className="h-7 w-7">
                <AvatarFallback className="text-[10px] bg-[#B87333] text-white">
                  {getUserInitials()}
                </AvatarFallback>
              </Avatar>
              <div className="hidden sm:flex sm:flex-col sm:items-start">
                <span className="text-sm font-medium leading-none">
                  {getFullName()}
                </span>
                {user?.rol?.nombre && (
                  <span className="text-[10px] text-muted-foreground leading-none mt-0.5">
                    {user.rol.nombre}
                  </span>
                )}
              </div>
            </Button>
          </DropdownMenuTrigger>
          <DropdownMenuContent align="end" className="w-56">
            <div className="px-2 py-1.5">
              <p className="text-sm font-medium">{getFullName()}</p>
              {user?.empresa?.nombre && (
                <p className="text-xs text-muted-foreground truncate">{user.empresa.nombre}</p>
              )}
              {user?.rol?.nombre && (
                <p className="text-[10px] text-[#B87333] dark:text-[#D97706] font-medium mt-0.5">{user.rol.nombre}</p>
              )}
            </div>
            <DropdownMenuSeparator />
            <DropdownMenuItem onClick={handleLogout} className="text-destructive">
              <LogOut className="h-4 w-4 mr-2" />
              <span>Cerrar sesión</span>
            </DropdownMenuItem>
          </DropdownMenuContent>
        </DropdownMenu>
      </div>
    </header>
  );
}

export { Sidebar, LayoutHeader };
export { MENU_ITEMS, SIDEBAR_WIDTH_KEY, SIDEBAR_COLLAPSED_KEY };
export type { MenuItem, Vigencia };
