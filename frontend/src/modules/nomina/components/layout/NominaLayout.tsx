import { useState, useEffect } from 'react';
import { Outlet, useNavigate, useLocation } from 'react-router-dom';
import { cn } from '@/lib/utils';
import { useVigenciaContext } from '@/contexts/VigenciaContextDefinition';
import {
  Sidebar,
  LayoutHeader,
  MENU_ITEMS,
  SIDEBAR_WIDTH_KEY,
  SIDEBAR_COLLAPSED_KEY,
} from './NominaLayoutHelpers';
import type { Vigencia } from './NominaLayoutHelpers';

export function NominaLayout({ children }: { children?: React.ReactNode }) {
  const navigate = useNavigate();
  const location = useLocation();
  const [collapsed, setCollapsed] = useState(() => {
    const saved = localStorage.getItem(SIDEBAR_COLLAPSED_KEY);
    return saved === 'true';
  });
  const [sidebarWidth, setSidebarWidth] = useState(() => {
    const saved = localStorage.getItem(SIDEBAR_WIDTH_KEY);
    return saved ? parseInt(saved, 10) : 280;
  });
  const [mobileSidebarOpen, setMobileSidebarOpen] = useState(false);

  // Guardar estado del sidebar
  useEffect(() => {
    localStorage.setItem(SIDEBAR_COLLAPSED_KEY, collapsed.toString());
    if (!collapsed) {
      localStorage.setItem(SIDEBAR_WIDTH_KEY, sidebarWidth.toString());
    }
  }, [collapsed, sidebarWidth]);

  // ── Vigencia global (VigenciaContext) ──────────────────────────────
  const { vigenciaActual, vigencias: vigenciasGlobal, cambiarVigencia } = useVigenciaContext();
  const vigencias = vigenciasGlobal as Vigencia[];
  const currentVigencia = vigenciaActual?.anio.toString() ?? '';

  const handleVigenciaChange = (value: string) => {
    const found = vigencias.find((v) => v.anio.toString() === value);
    if (found) cambiarVigencia(found.id);
  };

  const currentMenuItem = MENU_ITEMS.find((item) => location.pathname.startsWith(item.path));

  const isMobile = typeof window !== 'undefined' && window.innerWidth < 1024;

  return (
    <div className="flex h-screen bg-background overflow-hidden">
      {/* Sidebar desktop */}
      <div className={cn('hidden lg:flex', collapsed && 'w-16')}>
        <Sidebar
          collapsed={collapsed}
          onToggleCollapse={() => setCollapsed(!collapsed)}
          onResize={setSidebarWidth}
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
          onResize={() => {}}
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
        <div className="flex-1 overflow-auto">
          <div className="p-6">
            {children ?? <Outlet />}
          </div>
        </div>
      </main>
    </div>
  );
}

export default NominaLayout;
