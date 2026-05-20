/**
 * Layout principal del módulo de Configuración
 *
 * Tema: Esmeralda / Teal — distinto a Nómina (azul) y Presupuestal (ámbar)
 * Soporta Light / Dark mode con useTheme
 * Sidebar colapsible con persistencia en localStorage
 * Header con toggle de tema, menú de usuario y botón volver contextual
 */

import { useState, useEffect } from 'react';
import { Outlet, NavLink, useNavigate, useLocation } from 'react-router-dom';
import {
  Settings, Building2, UserCheck, Percent, Users, Calendar,
  ChevronLeft, Menu, ChevronRight, LogOut,
} from 'lucide-react';
import { Button } from '@/components/ui/button';
import { Avatar, AvatarFallback } from '@/components/ui/avatar';
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuItem,
  DropdownMenuSeparator,
  DropdownMenuTrigger,
} from '@/components/ui/dropdown-menu';
import { configuracionColors } from '../../styles/configuracion-classes';
import { useTheme } from '@/contexts/ThemeContext';
import { cn } from '@/lib/utils';
import { useAuth } from '@/modules/autenticacion/hooks/useAuth';

// ============================================================================
// Configuración del menú
// ============================================================================

interface MenuItem {
  icon: React.ElementType;
  label: string;
  path: string;
  description?: string;
  soloEICE?: boolean;
}

const MENU_ITEMS: MenuItem[] = [
  { icon: Settings,  label: 'Inicio',            path: '/dashboard/configuracion',               description: 'Panel principal' },
  { icon: Building2, label: 'Entidad',            path: '/dashboard/configuracion/entidad',       description: 'Información institucional' },
  { icon: UserCheck, label: 'Responsables',       path: '/dashboard/configuracion/responsables',  description: 'Firmantes y aprobadores' },
  { icon: Percent,   label: 'Centros de Costos',  path: '/dashboard/configuracion/centros-costos', description: 'Distribución EICE', soloEICE: true },
  { icon: Users,     label: 'Usuarios y Roles',   path: '/dashboard/usuarios',                    description: 'Accesos del sistema' },
  { icon: Calendar,  label: 'Vigencias Fiscales', path: '/dashboard/presupuestal',                description: 'Periodos presupuestales' },
];

const SIDEBAR_COLLAPSED_KEY = 'configuracion-sidebar-collapsed';

// ============================================================================
// Sidebar
// ============================================================================

function Sidebar({
  collapsed,
  onToggleCollapse,
  currentPath,
}: {
  collapsed: boolean;
  onToggleCollapse: () => void;
  currentPath: string;
}) {
  const { user } = useAuth();
  const isEICE = user?.empresa?.tipo === 'EICE';

  const filteredItems = MENU_ITEMS.filter((item) => !item.soloEICE || isEICE);

  return (
    <aside
      className={cn(
        'flex flex-col border-r shrink-0 transition-all duration-300',
        configuracionColors.sidebar.bg,
        configuracionColors.sidebar.border,
        collapsed ? 'w-16' : 'w-[260px]',
      )}
    >
      {/* Header sidebar */}
      <div className="flex items-center justify-between p-4 border-b border-border">
        {!collapsed && (
          <div className="flex items-center gap-2">
            <div
              className={cn(
                'h-8 w-8 rounded-lg flex items-center justify-center',
                configuracionColors.moduleIcon,
              )}
            >
              <Settings className="h-4 w-4 text-white" />
            </div>
            <span className="font-semibold text-foreground text-sm">Configuración</span>
          </div>
        )}
        <Button
          variant="ghost"
          size="icon"
          onClick={onToggleCollapse}
          className={cn('h-8 w-8', configuracionColors.sidebar.inactive)}
        >
          {collapsed ? <Menu className="h-4 w-4" /> : <ChevronLeft className="h-4 w-4" />}
        </Button>
      </div>

      {/* Sección label */}
      {!collapsed && (
        <div className="px-4 pt-3 pb-1">
          <p className="text-[10px] font-bold uppercase tracking-wider text-muted-foreground">
            Módulos
          </p>
        </div>
      )}

      {/* Navegación */}
      <nav className="flex-1 overflow-y-auto p-2">
        <ul className="space-y-0.5">
          {filteredItems.map((item) => {
            const isActive =
              currentPath === item.path ||
              (item.path !== '/dashboard/configuracion' && currentPath.startsWith(item.path));
            return (
              <li key={item.path}>
                <NavLink
                  to={item.path}
                  end={item.path === '/dashboard/configuracion'}
                  className={({ isActive: ia }) =>
                    cn(
                      'flex items-center gap-3 px-3 py-2.5 rounded-lg transition-all duration-200 group',
                      ia
                        ? configuracionColors.sidebar.active
                        : cn(configuracionColors.sidebar.inactive, configuracionColors.sidebar.hover),
                    )
                  }
                  title={collapsed ? item.label : undefined}
                >
                  <item.icon
                    className={cn(
                      'h-4 w-4 flex-shrink-0 transition-colors',
                      isActive
                        ? configuracionColors.sidebar.activeIcon
                        : 'text-slate-500 dark:text-slate-400',
                    )}
                  />
                  {!collapsed && (
                    <div className="flex-1 min-w-0">
                      <span className="font-medium truncate text-sm block">{item.label}</span>
                      {item.description && (
                        <p className="text-[10px] text-muted-foreground truncate leading-tight">
                          {item.description}
                        </p>
                      )}
                    </div>
                  )}
                  {isActive && !collapsed && (
                    <ChevronRight
                      className={cn('h-3.5 w-3.5 flex-shrink-0 ml-auto', configuracionColors.sidebar.activeIcon)}
                    />
                  )}
                </NavLink>
              </li>
            );
          })}
        </ul>
      </nav>

      {/* Volver al menú principal */}
      <div className="p-2 border-t border-border">
        <Button
          variant="ghost"
          className={cn(
            'w-full justify-start gap-2 text-sm',
            configuracionColors.sidebar.inactive,
            configuracionColors.sidebar.hover,
          )}
          onClick={() => (window.location.href = '/dashboard')}
        >
          <ChevronLeft className="h-4 w-4" />
          {!collapsed && <span>Volver a Módulos</span>}
        </Button>
      </div>
    </aside>
  );
}

// ============================================================================
// Header
// ============================================================================

function LayoutHeader({
  menuItem,
  onToggleMobileSidebar,
}: {
  menuItem?: MenuItem;
  onToggleMobileSidebar: () => void;
}) {
  const navigate = useNavigate();
  const location = useLocation();
  const { resolvedTheme, toggleTheme } = useTheme();
  const isDark = resolvedTheme === 'dark';
  const { user, logout } = useAuth();

  const isIndex = location.pathname === '/dashboard/configuracion';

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
        'flex items-center justify-between px-4 py-3 border-b h-16',
        configuracionColors.header.bg,
        configuracionColors.header.border,
      )}
    >
      {/* Toggle mobile */}
      <Button
        variant="ghost"
        size="icon"
        onClick={onToggleMobileSidebar}
        className="lg:hidden"
      >
        <Menu className="h-5 w-5" />
      </Button>

      {/* Título + botón volver contextual */}
      <div className="flex items-center gap-3">
        {!isIndex && (
          <Button
            variant="ghost"
            size="sm"
            className={cn('gap-1.5 text-sm', configuracionColors.sidebar.inactive, configuracionColors.sidebar.hover)}
            onClick={() => navigate('/dashboard/configuracion')}
            title="Volver al inicio de Configuración"
          >
            <ChevronLeft className="h-4 w-4" />
            <span className="hidden sm:inline">Inicio</span>
          </Button>
        )}
        {menuItem?.icon && (
          <div
            className={cn(
              'h-8 w-8 rounded-lg flex items-center justify-center',
              configuracionColors.entidad.bgIcon,
            )}
          >
            <menuItem.icon className={cn('h-4 w-4', configuracionColors.entidad.icon)} />
          </div>
        )}
        <div>
          <h1 className="text-base font-semibold text-foreground leading-tight">
            {menuItem?.label || 'Configuración del Sistema'}
          </h1>
          {menuItem?.description && (
            <p className="text-xs text-muted-foreground leading-none mt-0.5">
              {menuItem.description}
            </p>
          )}
        </div>
      </div>

      {/* Acciones header */}
      <div className="flex items-center gap-1.5">
        {/* Toggle tema */}
        <Button
          variant="ghost"
          size="icon"
          onClick={toggleTheme}
          className={cn('h-9 w-9', configuracionColors.sidebar.inactive)}
          title={isDark ? 'Cambiar a modo claro' : 'Cambiar a modo oscuro'}
        >
          {isDark ? (
            <svg className="h-4 w-4" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
              <circle cx="12" cy="12" r="5" />
              <path d="M12 1v2M12 21v2M4.22 4.22l1.42 1.42M18.36 18.36l1.42 1.42M1 12h2M21 12h2M4.22 19.78l1.42-1.42M18.36 5.64l1.42-1.42" />
            </svg>
          ) : (
            <svg className="h-4 w-4" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
              <path d="M21 12.79A9 9 0 1111.21 3 7 7 0 0021 12.79z" />
            </svg>
          )}
        </Button>

        {/* Menú usuario */}
        <DropdownMenu>
          <DropdownMenuTrigger asChild>
            <Button variant="ghost" className="gap-2 h-9 px-2">
              <Avatar className="h-7 w-7">
                <AvatarFallback
                  className={cn('text-[10px] text-white', configuracionColors.moduleIcon)}
                >
                  {getUserInitials()}
                </AvatarFallback>
              </Avatar>
              <div className="hidden sm:flex sm:flex-col sm:items-start">
                <span className="text-sm font-medium leading-none">{getFullName()}</span>
                {user?.rol?.nombre && (
                  <span className="text-[10px] text-emerald-600 dark:text-emerald-400 leading-none mt-0.5">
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
                <p className="text-[10px] text-emerald-600 dark:text-emerald-400 font-medium mt-0.5">
                  {user.rol.nombre}
                </p>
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

// ============================================================================
// ConfiguracionLayout — Componente Principal
// ============================================================================

export function ConfiguracionLayout({ children }: { children?: React.ReactNode }) {
  const location = useLocation();
  const [collapsed, setCollapsed] = useState(() => {
    const saved = localStorage.getItem(SIDEBAR_COLLAPSED_KEY);
    return saved === 'true';
  });
  const [mobileSidebarOpen, setMobileSidebarOpen] = useState(false);

  useEffect(() => {
    localStorage.setItem(SIDEBAR_COLLAPSED_KEY, collapsed.toString());
  }, [collapsed]);

  const currentMenuItem = MENU_ITEMS.find(
    (item) =>
      item.path === location.pathname ||
      (item.path !== '/dashboard/configuracion' && location.pathname.startsWith(item.path)),
  );

  return (
    <div className="flex h-screen bg-background overflow-hidden">
      {/* Sidebar desktop */}
      <div className="hidden lg:flex">
        <Sidebar
          collapsed={collapsed}
          onToggleCollapse={() => setCollapsed(!collapsed)}
          currentPath={location.pathname}
        />
      </div>

      {/* Overlay mobile */}
      {mobileSidebarOpen && (
        <div
          className="fixed inset-0 bg-black/50 z-50 lg:hidden"
          onClick={() => setMobileSidebarOpen(false)}
        />
      )}

      {/* Sidebar mobile */}
      <div
        className={cn(
          'fixed inset-y-0 left-0 z-50 lg:hidden transition-transform duration-300',
          mobileSidebarOpen ? 'translate-x-0' : '-translate-x-full',
        )}
      >
        <Sidebar
          collapsed={false}
          onToggleCollapse={() => setMobileSidebarOpen(false)}
          currentPath={location.pathname}
        />
      </div>

      {/* Contenido principal */}
      <main className="flex-1 flex flex-col overflow-hidden">
        <LayoutHeader
          menuItem={currentMenuItem}
          onToggleMobileSidebar={() => setMobileSidebarOpen(true)}
        />
        <div className="flex-1 overflow-auto">
          {children ?? <Outlet />}
        </div>
      </main>
    </div>
  );
}

export default ConfiguracionLayout;

