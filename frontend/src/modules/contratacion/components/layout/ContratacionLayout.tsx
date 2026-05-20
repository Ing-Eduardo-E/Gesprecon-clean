import { useState, useEffect } from 'react';
import { Outlet, NavLink, useNavigate, useLocation } from 'react-router-dom';
import {
    LayoutDashboard,
    FileText,
    Briefcase,
    Settings,
    ChevronLeft,
    Menu,
    ChevronRight,
    LogOut,
    Building2,
    FileSignature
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
import { useTheme } from '@/contexts/ThemeContext';
import { useVigenciaContext } from '@/contexts/VigenciaContextDefinition';
import { useQuery } from '@tanstack/react-query';
import api from '@/services/api';
import { cn } from '@/lib/utils';
import { useAuth } from '@/modules/autenticacion/hooks/useAuth';

// ============================================================================
// Tipos
// ============================================================================

interface MenuItem {
    icon: React.ElementType;
    label: string;
    path: string;
    badge?: string | number;
    description?: string;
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
    { icon: LayoutDashboard, label: 'Dashboard', path: '/dashboard/contratacion', description: 'Vista general' },
    { icon: Briefcase, label: 'Procesos', path: '/dashboard/contratacion/procesos', description: 'Procesos precontractuales' },
    { icon: FileSignature, label: 'Contratos', path: '/dashboard/contratacion/contratos', description: 'Ejecución y legalización' },
    { icon: FileText, label: 'Documentos', path: '/dashboard/contratacion/documentos', description: 'Estudios, minutas, pólizas' },
    { icon: Settings, label: 'Configuración', path: '/dashboard/contratacion/configuracion', description: 'Ajustes del módulo' },
];

const SIDEBAR_COLLAPSED_KEY = 'contratacion-sidebar-collapsed';

// ============================================================================
// Componente Sidebar
// ============================================================================

function Sidebar({
    collapsed,
    onToggleCollapse,
    currentPath,
    vigencias,
    currentVigencia,
    onVigenciaChange,
}: {
    collapsed: boolean;
    onToggleCollapse: () => void;
    currentPath: string;
    vigencias?: Vigencia[];
    currentVigencia: string;
    onVigenciaChange: (value: string) => void;
}) {
    return (
        <aside
            className={cn(
                'flex flex-col border-r transition-all duration-300',
                'bg-white dark:bg-slate-900 border-slate-200 dark:border-slate-800',
                !collapsed && 'w-[280px]',
            )}
        >
            {/* Header del Sidebar */}
            <div className="flex items-center justify-between p-4 border-b border-border">
                {!collapsed && (
                    <div className="flex items-center gap-3">
                        <div
                            className={cn(
                                'h-8 w-8 rounded-lg flex items-center justify-center',
                                'bg-teal-600',
                            )}
                        >
                            <FileSignature className="h-4 w-4 text-white" />
                        </div>
                        <span className="font-semibold text-slate-900 dark:text-slate-50">Contratación</span>
                    </div>
                )}
                <Button
                    variant="ghost"
                    size="icon"
                    onClick={onToggleCollapse}
                    className={cn('h-8 w-8', 'text-slate-500 hover:text-slate-900 dark:text-slate-400 dark:hover:text-slate-50')}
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
                            {!vigencias || !Array.isArray(vigencias) || vigencias.length === 0 ? (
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
                    {MENU_ITEMS.map((item) => {
                        const isActive = currentPath === item.path || (currentPath.startsWith(item.path) && item.path !== '/dashboard/contratacion');
                        return (
                            <li key={item.path}>
                                <NavLink
                                    to={item.path}
                                    end={item.path === '/dashboard/contratacion'}
                                    className={() =>
                                        cn(
                                            'flex items-center gap-3 px-3 py-2.5 rounded-lg transition-all duration-200',
                                            'group',
                                            isActive
                                                ? 'bg-teal-50 dark:bg-teal-900/50 text-teal-700 dark:text-teal-300'
                                                : 'text-slate-600 dark:text-slate-400 hover:bg-slate-100 dark:hover:bg-slate-800 hover:text-slate-900 dark:hover:text-slate-200',
                                        )
                                    }
                                    title={collapsed ? item.label : undefined}
                                >
                                    <item.icon
                                        className={cn(
                                            'h-5 w-5 flex-shrink-0 transition-colors',
                                            isActive ? 'text-teal-600 dark:text-teal-400' : 'text-slate-500 dark:text-slate-400',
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
                                        <ChevronRight className="h-4 w-4 flex-shrink-0 ml-auto" />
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
                        'text-slate-600 dark:text-slate-400 hover:text-slate-900 dark:hover:text-slate-200 hover:bg-slate-100 dark:hover:bg-slate-800',
                    )}
                    onClick={() => window.location.href = '/dashboard'}
                >
                    <Building2 className="h-4 w-4" />
                    {!collapsed && <span>Volver a Módulos</span>}
                </Button>
            </div>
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
                'border-slate-200 dark:border-slate-800',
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
                            'bg-teal-100 dark:bg-teal-900/50',
                        )}
                    >
                        <menuItem.icon className="h-4 w-4 text-teal-600 dark:text-teal-400" />
                    </div>
                )}
                <div>
                    <h1 className="text-lg font-semibold text-foreground">
                        {menuItem?.label || 'Contratación'}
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
                    className="text-slate-500 hover:text-slate-900 hover:bg-slate-100 dark:text-slate-400 dark:hover:text-slate-50 dark:hover:bg-slate-800"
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
                        <Button variant="ghost" className="gap-2 h-9 px-2 hover:bg-slate-100 dark:hover:bg-slate-800 rounded-full sm:rounded-md">
                            <Avatar className="h-7 w-7">
                                <AvatarFallback className="text-[10px] bg-teal-600 text-white font-semibold">
                                    {getUserInitials()}
                                </AvatarFallback>
                            </Avatar>
                            <div className="hidden sm:flex sm:flex-col sm:items-start">
                                <span className="text-sm font-medium leading-none text-slate-800 dark:text-slate-200">
                                    {getFullName()}
                                </span>
                                {user?.rol?.nombre && (
                                    <span className="text-[10px] text-slate-500 dark:text-slate-400 leading-none mt-0.5">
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
                                <p className="text-[10px] text-teal-600 dark:text-teal-400 font-medium mt-0.5">{user.rol.nombre}</p>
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
// ContratacionLayout - Componente Principal
// ============================================================================

export function ContratacionLayout({ children }: { children?: React.ReactNode }) {
    const location = useLocation();
    // CRÍTICO: usar vigenciaActual del contexto, nunca new Date().getFullYear()
    const { vigenciaActual } = useVigenciaContext();
    const [collapsed, setCollapsed] = useState(() => {
        const saved = localStorage.getItem(SIDEBAR_COLLAPSED_KEY);
        return saved === 'true';
    });
    const [mobileSidebarOpen, setMobileSidebarOpen] = useState(false);
    const [currentVigencia, setCurrentVigencia] = useState(() => {
        // Prioridad: localStorage → sin valor (se sincroniza con vigenciaActual por useEffect)
        const saved = localStorage.getItem('nomina_vigencia_anio');
        return saved || '';
    });

    // Sincronizar con la vigencia activa del contexto cuando no hay valor en localStorage
    useEffect(() => {
        if (!currentVigencia && vigenciaActual?.anio) {
            setCurrentVigencia(vigenciaActual.anio.toString());
        }
    }, [vigenciaActual?.anio, currentVigencia]);

    // Guardar estado del sidebar
    useEffect(() => {
        localStorage.setItem(SIDEBAR_COLLAPSED_KEY, collapsed.toString());
    }, [collapsed]);

    // Vigencias
    const { data: vigencias } = useQuery<Vigencia[]>({
        queryKey: ['vigencias'],
        queryFn: async () => {
            const response = await api.get('/vigencias/');
            // El backend usa _api_response: {success, data, message, errors, timestamp}
            const payload = response.data?.data ?? response.data;
            return Array.isArray(payload) ? payload : (payload?.results ?? []);
        },
    });

    // Actualizar vigencia y guardar
    const handleVigenciaChange = (value: string) => {
        setCurrentVigencia(value);
        localStorage.setItem('nomina_vigencia_anio', value);
        window.dispatchEvent(new CustomEvent('nomina-vigencia-changed', { detail: { value } }));
    };

    const currentMenuItem = MENU_ITEMS.find((item) => {
        if (item.path === '/dashboard/contratacion') {
            return location.pathname === item.path;
        }
        return location.pathname.startsWith(item.path);
    }) || MENU_ITEMS[0];

    return (
        <div className="flex h-screen bg-slate-50 dark:bg-slate-950 overflow-hidden text-slate-900 dark:text-slate-50">
            {/* Sidebar desktop */}
            <div className={cn('hidden lg:flex', collapsed && 'w-16')}>
                <Sidebar
                    collapsed={collapsed}
                    onToggleCollapse={() => setCollapsed(!collapsed)}
                    currentPath={location.pathname}
                    vigencias={vigencias}
                    currentVigencia={currentVigencia}
                    onVigenciaChange={handleVigenciaChange}
                />
            </div>

            {/* Sidebar mobile overlay */}
            {mobileSidebarOpen && (
                <div
                    className="fixed inset-0 bg-black/50 z-50 lg:hidden"
                    onClick={() => setMobileSidebarOpen(false)}
                />
            )}

            {/* Sidebar mobile */}
            <div
                className={cn(
                    'fixed inset-y-0 left-0 z-50 lg:hidden',
                    'transition-transform duration-300',
                    mobileSidebarOpen ? 'translate-x-0' : '-translate-x-full',
                )}
            >
                <Sidebar
                    collapsed={false}
                    onToggleCollapse={() => setMobileSidebarOpen(false)}
                    currentPath={location.pathname}
                    vigencias={vigencias}
                    currentVigencia={currentVigencia}
                    onVigenciaChange={handleVigenciaChange}
                />
            </div>

            {/* Contenido principal */}
            <main className="flex-1 flex flex-col overflow-hidden">
                <LayoutHeader
                    menuItem={currentMenuItem}
                    onToggleMobileSidebar={() => setMobileSidebarOpen(true)}
                />
                <div className="flex-1 overflow-auto bg-slate-50 dark:bg-slate-950">
                    <div className="p-6 h-full">
                        {children ?? <Outlet />}
                    </div>
                </div>
            </main>
        </div>
    );
}

export default ContratacionLayout;
