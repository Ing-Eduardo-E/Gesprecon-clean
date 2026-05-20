/**
 * UserPreferencesContext - Sistema de preferencias de usuario
 * Sistema GESPRECON - Frontend
 *
 * Maneja las preferencias personalizables del usuario con persistencia en localStorage
 * Incluye: escala de interfaz, densidad, formato de números/fechas, notificaciones, etc.
 */

import React, { createContext, useContext, useEffect, useState, useCallback } from 'react'
import { logger } from '@/utils/logger'

// Tipos de preferencias
export type InterfaceScale = 'small' | 'normal' | 'large'
export type ContentDensity = 'compact' | 'normal' | 'spacious'
export type NumberFormat = 'full' | 'thousands' | 'millions'
export type DateFormat = 'dd/mm/yyyy' | 'yyyy-mm-dd' | 'mm/dd/yyyy'
export type SidebarBehavior = 'expanded' | 'collapsed' | 'auto'

export interface UserPreferences {
  // Apariencia
  interfaceScale: InterfaceScale
  contentDensity: ContentDensity
  reducedMotion: boolean
  highContrast: boolean

  // Navegación
  sidebarBehavior: SidebarBehavior

  // Formatos
  numberFormat: NumberFormat
  dateFormat: DateFormat

  // Notificaciones
  notificationsEnabled: boolean
  notificationSound: boolean

  // Tablas
  defaultPageSize: number
}

const defaultPreferences: UserPreferences = {
  interfaceScale: 'normal',
  contentDensity: 'normal',
  reducedMotion: false,
  highContrast: false,
  sidebarBehavior: 'auto',
  numberFormat: 'full',
  dateFormat: 'dd/mm/yyyy',
  notificationsEnabled: true,
  notificationSound: true,
  defaultPageSize: 10
}

interface UserPreferencesContextType {
  preferences: UserPreferences
  updatePreference: <K extends keyof UserPreferences>(key: K, value: UserPreferences[K]) => void
  updatePreferences: (updates: Partial<UserPreferences>) => void
  resetPreferences: () => void
  formatNumber: (value: number) => string
  formatDate: (date: Date | string) => string
}

const UserPreferencesContext = createContext<UserPreferencesContextType | undefined>(undefined)

const STORAGE_KEY = 'gesprecon-user-preferences'

// Factores de escala para las variables CSS
const scaleFactors: Record<InterfaceScale, number> = {
  small: 0.85,
  normal: 1,
  large: 1.15
}

// Valores base de tipografía (en px)
const baseFontSizes = {
  code: 11,
  title: 14,
  subtitle: 13,
  description: 16,
  valueSm: 28,
  valueMd: 36,
  valueLg: 48
}

// Factores de espaciado para densidad
const densitySpacing: Record<ContentDensity, { padding: string; gap: string }> = {
  compact: { padding: '0.5rem', gap: '0.5rem' },
  normal: { padding: '1rem', gap: '1rem' },
  spacious: { padding: '1.5rem', gap: '1.5rem' }
}

interface UserPreferencesProviderProps {
  children: React.ReactNode
}

export const UserPreferencesProvider: React.FC<UserPreferencesProviderProps> = ({ children }) => {
  const [preferences, setPreferences] = useState<UserPreferences>(() => {
    if (typeof window !== 'undefined') {
      try {
        const stored = localStorage.getItem(STORAGE_KEY)
        if (stored) {
          const parsed = JSON.parse(stored)
          return { ...defaultPreferences, ...parsed }
        }
      } catch (e) {
        logger.warn('Error al cargar preferencias de usuario:', e)
      }
    }
    return defaultPreferences
  })

  // Aplicar escala de interfaz a las variables CSS
  const applyInterfaceScale = useCallback((scale: InterfaceScale) => {
    const factor = scaleFactors[scale]
    const root = document.documentElement

    root.style.setProperty('--font-size-code', `${Math.round(baseFontSizes.code * factor)}px`)
    root.style.setProperty('--font-size-title', `${Math.round(baseFontSizes.title * factor)}px`)
    root.style.setProperty('--font-size-subtitle', `${Math.round(baseFontSizes.subtitle * factor)}px`)
    root.style.setProperty('--font-size-description', `${Math.round(baseFontSizes.description * factor)}px`)
    root.style.setProperty('--font-size-value-sm', `${Math.round(baseFontSizes.valueSm * factor)}px`)
    root.style.setProperty('--font-size-value-md', `${Math.round(baseFontSizes.valueMd * factor)}px`)
    root.style.setProperty('--font-size-value-lg', `${Math.round(baseFontSizes.valueLg * factor)}px`)
  }, [])

  // Aplicar densidad de contenido
  const applyContentDensity = useCallback((density: ContentDensity) => {
    const root = document.documentElement
    const spacing = densitySpacing[density]

    root.style.setProperty('--content-padding', spacing.padding)
    root.style.setProperty('--content-gap', spacing.gap)

    // Agregar clase de densidad al body
    document.body.classList.remove('density-compact', 'density-normal', 'density-spacious')
    document.body.classList.add(`density-${density}`)
  }, [])

  // Aplicar reducción de movimiento
  const applyReducedMotion = useCallback((reduced: boolean) => {
    if (reduced) {
      document.documentElement.classList.add('reduce-motion')
    } else {
      document.documentElement.classList.remove('reduce-motion')
    }
  }, [])

  // Aplicar alto contraste
  const applyHighContrast = useCallback((enabled: boolean) => {
    if (enabled) {
      document.documentElement.classList.add('high-contrast')
    } else {
      document.documentElement.classList.remove('high-contrast')
    }
  }, [])

  // Aplicar todas las preferencias visuales
  useEffect(() => {
    applyInterfaceScale(preferences.interfaceScale)
    applyContentDensity(preferences.contentDensity)
    applyReducedMotion(preferences.reducedMotion)
    applyHighContrast(preferences.highContrast)
  }, [
    preferences.interfaceScale,
    preferences.contentDensity,
    preferences.reducedMotion,
    preferences.highContrast,
    applyInterfaceScale,
    applyContentDensity,
    applyReducedMotion,
    applyHighContrast
  ])

  // Persistir preferencias
  useEffect(() => {
    try {
      localStorage.setItem(STORAGE_KEY, JSON.stringify(preferences))
    } catch (e) {
      logger.warn('Error al guardar preferencias de usuario:', e)
    }
  }, [preferences])

  const updatePreference = useCallback(<K extends keyof UserPreferences>(
    key: K,
    value: UserPreferences[K]
  ) => {
    setPreferences(prev => ({ ...prev, [key]: value }))
  }, [])

  const updatePreferences = useCallback((updates: Partial<UserPreferences>) => {
    setPreferences(prev => ({ ...prev, ...updates }))
  }, [])

  const resetPreferences = useCallback(() => {
    setPreferences(defaultPreferences)
    localStorage.removeItem(STORAGE_KEY)
  }, [])

  // Formatear números según preferencia
  const formatNumber = useCallback((value: number): string => {
    const absValue = Math.abs(value)
    const sign = value < 0 ? '-' : ''

    switch (preferences.numberFormat) {
      case 'millions':
        if (absValue >= 1000000) {
          return `${sign}$${(absValue / 1000000).toFixed(1)}M`
        }
        if (absValue >= 1000) {
          return `${sign}$${(absValue / 1000).toFixed(0)}K`
        }
        return `${sign}$${absValue.toLocaleString('es-CO')}`

      case 'thousands':
        if (absValue >= 1000) {
          return `${sign}$${(absValue / 1000).toFixed(0)}K`
        }
        return `${sign}$${absValue.toLocaleString('es-CO')}`

      case 'full':
      default:
        return `${sign}$${absValue.toLocaleString('es-CO')}`
    }
  }, [preferences.numberFormat])

  // Formatear fechas según preferencia
  const formatDate = useCallback((date: Date | string): string => {
    const d = typeof date === 'string' ? new Date(date) : date

    if (isNaN(d.getTime())) {
      return 'Fecha inválida'
    }

    const day = String(d.getDate()).padStart(2, '0')
    const month = String(d.getMonth() + 1).padStart(2, '0')
    const year = d.getFullYear()

    switch (preferences.dateFormat) {
      case 'yyyy-mm-dd':
        return `${year}-${month}-${day}`
      case 'mm/dd/yyyy':
        return `${month}/${day}/${year}`
      case 'dd/mm/yyyy':
      default:
        return `${day}/${month}/${year}`
    }
  }, [preferences.dateFormat])

  return (
    <UserPreferencesContext.Provider value={{
      preferences,
      updatePreference,
      updatePreferences,
      resetPreferences,
      formatNumber,
      formatDate
    }}>
      {children}
    </UserPreferencesContext.Provider>
  )
}

// Hook para usar las preferencias
export const useUserPreferences = (): UserPreferencesContextType => {
  const context = useContext(UserPreferencesContext)
  if (context === undefined) {
    throw new Error('useUserPreferences debe usarse dentro de un UserPreferencesProvider')
  }
  return context
}

// Hook opcional que no arroja error si no hay provider
export const useUserPreferencesOptional = (): UserPreferencesContextType | null => {
  const context = useContext(UserPreferencesContext)
  return context ?? null
}
