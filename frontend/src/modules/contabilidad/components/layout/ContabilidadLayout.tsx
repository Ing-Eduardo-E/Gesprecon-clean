/**
 * Layout Independiente del Módulo de Contabilidad Pública RCP-CGN
 * Patrón: igual que PresupuestalLayout
 */

import React, { useState } from 'react'
import { Outlet } from 'react-router-dom'
import { Sun, Moon } from 'lucide-react'
import { useTheme } from '@/contexts/ThemeContext'
import { useVigenciaContext } from '@/contexts/VigenciaContextDefinition'
import { ContabilidadSidebar } from './ContabilidadSidebar'

export const ContabilidadLayout: React.FC<{ children?: React.ReactNode }> = ({ children }) => {
  const [sidebarOpen, setSidebarOpen] = useState(false)
  const { resolvedTheme, toggleTheme } = useTheme()
  const isDark = resolvedTheme === 'dark'
  const { vigenciaActual } = useVigenciaContext()

  return (
    <div className="flex h-screen" style={{ backgroundColor: 'var(--cont-bg, #0F0F0F)' }}>
      {/* Sidebar */}
      <ContabilidadSidebar isOpen={sidebarOpen} onClose={() => setSidebarOpen(false)} />

      {/* Main Content */}
      <main className="flex flex-1 flex-col overflow-hidden">
        {/* Top Bar */}
        <div
          className="flex h-14 shrink-0 items-center justify-between border-b px-6 lg:px-10"
          style={{ borderColor: 'var(--cont-sidebar-border, #2a2a2a)' }}
        >
          <div className="flex items-center gap-3">
            {/* Mobile menu toggle */}
            <button
              onClick={() => setSidebarOpen(!sidebarOpen)}
              className="lg:hidden"
              style={{ color: 'var(--cont-sidebar-text-muted)' }}
              aria-label="Abrir menú de navegación"
            >
              <svg className="h-5 w-5" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M4 6h16M4 12h16M4 18h16" />
              </svg>
            </button>
            <span
              className="font-mono text-[11px] tracking-widest"
              style={{ color: 'var(--cont-sidebar-text-muted)' }}
            >
              GESPRECON / CONTABILIDAD / RCP-CGN
            </span>
          </div>

          <div className="flex items-center gap-4">
            {/* Toggle tema */}
            <button
              onClick={toggleTheme}
              className="p-2 rounded transition-colors"
              style={{ ':hover': { backgroundColor: 'var(--cont-bg)' } } as React.CSSProperties}
              aria-label={isDark ? 'Cambiar a modo claro' : 'Cambiar a modo oscuro'}
            >
              {isDark ? (
                <Sun className="h-4 w-4 text-yellow-400" />
              ) : (
                <Moon className="h-4 w-4" style={{ color: 'var(--cont-sidebar-text-muted)' }} />
              )}
            </button>

            {/* Vigencia badge */}
            {vigenciaActual && (
              <div
                className="hidden items-center gap-2 border-2 px-4 py-1.5 sm:flex"
                style={{ borderColor: '#A78BFA', backgroundColor: 'var(--cont-sidebar-bg)' }}
              >
                <span className="inline-block h-2 w-2" style={{ backgroundColor: '#A78BFA' }} />
                <span
                  className="text-[11px] font-bold tracking-widest"
                  style={{ color: '#A78BFA' }}
                >
                  VIGENCIA {vigenciaActual.anio}
                </span>
              </div>
            )}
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
