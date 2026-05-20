/**
 * Sistema de Temas del Módulo de Contabilidad
 * Permite alternar entre temas Claro y Oscuro de forma consistente
 * Define variables CSS dinámicas para todo el módulo
 */

import React, { createContext, useContext, useCallback, useMemo, useState, useEffect, ReactNode } from 'react'

// ──────────────────────────────────────────────────────────────────────────────────────────
// Interfaz del Tema
// ──────────────────────────────────────────────────────────────────────────────────────────

export interface ContabilidadTheme {
  // Colores principales
  primary: string
  secondary: string
  success: string
  danger: string
  warning: string

  // Colores de texto
  text: string
  textMuted: string
  textActive: string

  // Colores de fondo y bordes
  background: string
  surface: string
  border: string
  borderLight: string

  // Colores de contenedores
  card: string
  sidebar: string
  sidebarText: string
  sidebarTextMuted: string
  sidebarTextActive: string

  // Sombras
  shadow: string
  shadowLight: string

  // Colores de estados financieros
  positivo: string
  negativo: string
  neutro: string
}

// ──────────────────────────────────────────────────────────────────────────────────────────────────
// Definición de Temas
// ──────────────────────────────────────────────────────────────────────────────────────────────────

export const CONTABILIDAD_THEMES: Record<'light' | 'dark', ContabilidadTheme> = {
  light: {
    // Colores principales - Inspirados en sistema contable profesional
    primary: '#2563EB',
    secondary: '#64748B',
    success: '#10B981',
    danger: '#EF4444',
    warning: '#F59E0B',

    // Colores de texto
    text: '#1F2937',
    textMuted: '#64748B',
    textActive: '#1A1F2E',

    // Colores de fondo y bordes
    background: '#F8FAFC',
    surface: '#FFFFFF',
    border: '#E2E8F0',
    borderLight: '#F1F5F9',

    // Colores de contenedores
    card: '#FFFFFF',
    sidebar: '#141414',
    sidebarText: '#FFFFFF',
    sidebarTextMuted: '#9CA3AF',
    sidebarTextActive: '#FFFFFF',

    // Sombras
    shadow: '0 4px 6px -1px rgba(0, 0, 0, 0.07)',
    shadowLight: '0 1px 2px 0 rgba(0, 0, 0, 0.05)',

    // Colores de estados financieros
    positivo: '#10B981',
    negativo: '#EF4444',
    neutro: '#64748B',
  },
  dark: {
    // Colores principales - Modo oscuro optimizado
    primary: '#3B82F6',
    secondary: '#6366F1',
    success: '#059669',
    danger: '#DC2626',
    warning: '#F59E0B',

    // Colores de texto
    text: '#F1F5F9',
    textMuted: '#9CA3AF',
    textActive: '#F8FAFC',

    // Colores de fondo y bordes
    background: '#0F172A',
    surface: '#1E293B',
    border: '#374151',
    borderLight: '#2A2A3A',

    // Colores de contenedores
    card: '#1E293B',
    sidebar: '#0F172A',
    sidebarText: '#F1F5F9',
    sidebarTextMuted: '#9CA3AF',
    sidebarTextActive: '#F8FAFC',

    // Sombras
    shadow: '0 4px 12px -2px rgba(0, 0, 0, 0.4)',
    shadowLight: '0 2px 8px -1px rgba(0, 0, 0, 0.2)',

    // Colores de estados financieros
    positivo: '#10B981',
    negativo: '#EF4444',
    neutro: '#64748B',
  },
}

// ──────────────────────────────────────────────────────────────────────────────────────────────────
// Type Guards
// ──────────────────────────────────────────────────────────────────────────────────────────────────

export type ThemeMode = 'light' | 'dark'

// ──────────────────────────────────────────────────────────────────────────────────────────────────
// Context del Tema
// ──────────────────────────────────────────────────────────────────────────────────────────────────

interface ContabilidadThemeContextType {
  theme: ContabilidadTheme
  mode: ThemeMode
  toggleTheme: () => void
}

export const ContabilidadThemeContext = createContext<ContabilidadThemeContextType | undefined>(undefined)

// ──────────────────────────────────────────────────────────────────────────────────────────────────
// Hook personalizado para acceder al tema
// ──────────────────────────────────────────────────────────────────────────────────────────────────

interface UseContabilidadThemeReturn {
  theme: ContabilidadTheme
  mode: ThemeMode
  toggleTheme: () => void
}

export const useContabilidadTheme = (): UseContabilidadThemeReturn => {
  const context = useContext(ContabilidadThemeContext)

  if (!context) {
    // Fallback a tema claro si el contexto no está disponible
    return {
      theme: CONTABILIDAD_THEMES.light,
      mode: 'light' as ThemeMode,
      toggleTheme: () => {},
    }
  }

  return {
    theme: context.theme,
    mode: context.mode,
    toggleTheme: context.toggleTheme,
  }
}

// ──────────────────────────────────────────────────────────────────────────────────────────────────────────
// Provider del Tema
// ──────────────────────────────────────────────────────────────────────────────────────────────────────────

interface ContabilidadThemeProviderProps {
  children: ReactNode
  defaultTheme?: 'light' | 'dark'
}

export const ContabilidadThemeProvider: React.FC<ContabilidadThemeProviderProps> = ({
  children,
  defaultTheme = 'light',
}) => {
  const [mode, setMode] = useState<ThemeMode>(defaultTheme)
  const [theme, setTheme] = useState<ContabilidadTheme>(CONTABILIDAD_THEMES[defaultTheme])

  // Detectar preferencia del sistema
  useEffect(() => {
    const mediaQuery = window.matchMedia('(prefers-color-scheme: dark)')
    const prefersDark = mediaQuery.matches

    // Solo aplicar preferencia del sistema si no hay un tema guardado
    const savedTheme = localStorage.getItem('contabilidad-theme')
    if (savedTheme) {
      setMode(savedTheme as ThemeMode)
      setTheme(CONTABILIDAD_THEMES[savedTheme as ThemeMode])
    } else if (prefersDark) {
      setMode('dark')
      setTheme(CONTABILIDAD_THEMES.dark)
    }
  }, [defaultTheme])

  // Guardar preferencia del usuario cuando cambia el tema manualmente
  const toggleTheme = useCallback(() => {
    setMode(prevMode => {
      const newMode = prevMode === 'light' ? 'dark' : 'light'
      setTheme(CONTABILIDAD_THEMES[newMode])
      localStorage.setItem('contabilidad-theme', newMode)
      return newMode
    })
  }, [])

  const contextValue = useMemo<ContabilidadThemeContextType>(() => ({
    theme,
    mode,
    toggleTheme,
  }), [theme, mode, toggleTheme])

  // Aplicar variables CSS al documento cuando cambia el tema
  useEffect(() => {
    const root = document.documentElement

    // Aplicar variables CSS dinámicas (nombres nuevos)
    Object.entries(theme).forEach(([key, value]) => {
      root.style.setProperty(`--cont-${key}`, value)
    })

    // ── Aliases legacy para compatibilidad con páginas existentes ──────────────
    // Las páginas usan nombres como --cont-sidebar-bg, --cont-sidebar-border, etc.
    root.style.setProperty('--cont-sidebar-bg',           theme.sidebar)
    root.style.setProperty('--cont-sidebar-border',       theme.border)
    root.style.setProperty('--cont-sidebar-text',         theme.sidebarText)
    root.style.setProperty('--cont-sidebar-text-muted',   theme.sidebarTextMuted)
    root.style.setProperty('--cont-sidebar-text-active',  theme.sidebarTextActive)
    root.style.setProperty('--cont-bg',                   theme.background)
    root.style.setProperty('--cont-logo-bg',              theme.sidebar)
    root.style.setProperty('--cont-logo-box-bg',          theme.surface)
    root.style.setProperty('--cont-logo-text',            theme.sidebarText)
    root.style.setProperty('--cont-logo-subtext',         theme.sidebarTextMuted)
    root.style.setProperty('--cont-border-color',         theme.border)
    root.style.setProperty('--cont-border-light-color',   theme.borderLight)

    // Aplicar clase para el modo
    root.setAttribute('data-contabilidad-theme', mode)
  }, [theme, mode])

  // Eliminar variables al desmontar
  useEffect(() => {
    return () => {
      const root = document.documentElement
      Object.keys(theme).forEach(key => {
        root.style.removeProperty(`--cont-${key}`)
      })
      // Limpiar también los aliases legacy
      const legacyVars = [
        '--cont-sidebar-bg', '--cont-sidebar-border', '--cont-sidebar-text',
        '--cont-sidebar-text-muted', '--cont-sidebar-text-active', '--cont-bg',
        '--cont-logo-bg', '--cont-logo-box-bg', '--cont-logo-text', '--cont-logo-subtext',
        '--cont-border-color', '--cont-border-light-color',
      ]
      legacyVars.forEach(v => root.style.removeProperty(v))
      root.removeAttribute('data-contabilidad-theme')
    }
  }, [])

  return (
    <ContabilidadThemeContext.Provider value={contextValue}>
      {children}
    </ContabilidadThemeContext.Provider>
  )
}
