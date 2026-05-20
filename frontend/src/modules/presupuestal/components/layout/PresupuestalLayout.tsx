/**
 * Layout Independiente del Módulo Presupuestal
 * Diseño basado en dashboard-presupuestal.pen
 */

import React, { useState } from 'react'
import { Outlet, useNavigate } from 'react-router-dom'
import { Sun, Moon, ArrowLeft } from 'lucide-react'
import { useTheme } from '@/contexts/ThemeContext'
import { PresupuestalSidebar } from './PresupuestalSidebar'

export const PresupuestalLayout: React.FC<{ children?: React.ReactNode }> = ({ children }) => {
  const [sidebarOpen, setSidebarOpen] = useState(false)
  const { resolvedTheme, toggleTheme } = useTheme()
  const isDark = resolvedTheme === 'dark'
  const navigate = useNavigate()

  return (
    <div className="flex h-screen bg-pres-bg">
      {/* Sidebar */}
      <PresupuestalSidebar isOpen={sidebarOpen} onClose={() => setSidebarOpen(false)} />

      {/* Main Content */}
      <main className="flex flex-1 flex-col overflow-hidden">
        {/* Top Bar */}
        <div className="flex h-14 shrink-0 items-center justify-between border-b border-pres-border px-6 lg:px-10">
          <div className="flex items-center gap-3">
            {/* Mobile menu toggle */}
            <button
              onClick={() => setSidebarOpen(!sidebarOpen)}
              className="text-pres-text-secondary hover:text-pres-text lg:hidden"
              aria-label="Abrir menú de navegación"
            >
              <svg className="h-5 w-5" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M4 6h16M4 12h16M4 18h16" />
              </svg>
            </button>
            {/* Volver a módulos */}
            <button
              onClick={() => navigate('/dashboard')}
              className="flex items-center gap-1.5 transition-all hover:opacity-80 hover:translate-x-[-2px]"
              aria-label="Volver a módulos del sistema"
            >
              <ArrowLeft className="h-3.5 w-3.5 text-pres-accent-yellow" />
              <span className="font-mono text-[11px] tracking-widest text-pres-accent-yellow hidden sm:inline">
                MÓDULOS
              </span>
            </button>
            <span className="font-mono text-[11px] tracking-widest text-pres-text-secondary hidden md:inline">
              GESPRECON / PRESUPUESTAL
            </span>
          </div>
          <div className="flex items-center gap-4">
            {/* Toggle tema claro/oscuro */}
            <button
              onClick={toggleTheme}
              className="p-2 rounded transition-colors hover:bg-pres-bg-inset"
              aria-label={isDark ? 'Cambiar a modo claro' : 'Cambiar a modo oscuro'}
              title={isDark ? 'Modo claro' : 'Modo oscuro'}
            >
              {isDark ? (
                <Sun className="h-4 w-4 text-yellow-400 transition-colors" />
              ) : (
                <Moon className="h-4 w-4 text-pres-text-secondary transition-colors" />
              )}
            </button>
            <div className="hidden items-center gap-2 border-2 border-[#FFD600] bg-pres-bg-card px-4 py-1.5 sm:flex">
              <span className="inline-block h-2 w-2 bg-[#FFD600]" />
              <span className="text-[11px] font-bold tracking-widest text-[#FFD600]">
                VIGENCIA 2025
              </span>
            </div>
          </div>
        </div>

        {/* Scroll Content */}
        <div className="flex-1 overflow-auto">
          {children || <Outlet />}
        </div>
      </main>
    </div>
  )
}
