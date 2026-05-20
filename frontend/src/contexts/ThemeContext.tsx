/**
 * ThemeProvider - Sistema de gestión de temas
 * Sistema GESPRECON - Frontend
 * 
 * Maneja el tema claro/oscuro/sistema de la aplicación
 * con persistencia en localStorage y sincronización con el DOM
 */

import React, { createContext, useContext, useEffect, useState } from 'react'

type Theme = 'light' | 'dark' | 'system'

interface ThemeContextType {
    theme: Theme
    resolvedTheme: 'light' | 'dark'
    setTheme: (theme: Theme) => void
    toggleTheme: () => void
}

const ThemeContext = createContext<ThemeContextType | undefined>(undefined)

interface ThemeProviderProps {
    children: React.ReactNode
    defaultTheme?: Theme
    storageKey?: string
}

export const ThemeProvider: React.FC<ThemeProviderProps> = ({
    children,
    defaultTheme = 'system',
    storageKey = 'gesprecon-theme'
}) => {
    const [theme, setThemeState] = useState<Theme>(() => {
        // Intentar recuperar del localStorage
        if (typeof window !== 'undefined') {
            const stored = localStorage.getItem(storageKey) as Theme | null
            if (stored && ['light', 'dark', 'system'].includes(stored)) {
                return stored
            }
        }
        return defaultTheme
    })

    const [resolvedTheme, setResolvedTheme] = useState<'light' | 'dark'>('light')

    // Función para resolver el tema actual
    const getResolvedTheme = (currentTheme: Theme): 'light' | 'dark' => {
        if (currentTheme === 'system') {
            if (typeof window !== 'undefined') {
                return window.matchMedia('(prefers-color-scheme: dark)').matches ? 'dark' : 'light'
            }
            return 'light'
        }
        return currentTheme
    }

    // Aplicar tema al DOM
    const applyTheme = (resolved: 'light' | 'dark') => {
        const root = window.document.documentElement
        root.classList.remove('light', 'dark')
        root.classList.add(resolved)

        // También actualizar el meta theme-color para móviles
        const metaThemeColor = document.querySelector('meta[name="theme-color"]')
        if (metaThemeColor) {
            metaThemeColor.setAttribute('content', resolved === 'dark' ? '#1e293b' : '#ffffff')
        }
    }

    // Efecto para inicializar y aplicar tema
    useEffect(() => {
        const resolved = getResolvedTheme(theme)
        setResolvedTheme(resolved)
        applyTheme(resolved)
    }, [theme])

    // Escuchar cambios en preferencia del sistema
    useEffect(() => {
        if (theme !== 'system') return

        const mediaQuery = window.matchMedia('(prefers-color-scheme: dark)')

        const handleChange = (e: MediaQueryListEvent) => {
            const resolved = e.matches ? 'dark' : 'light'
            setResolvedTheme(resolved)
            applyTheme(resolved)
        }

        mediaQuery.addEventListener('change', handleChange)
        return () => mediaQuery.removeEventListener('change', handleChange)
    }, [theme])

    // Función para cambiar tema
    const setTheme = (newTheme: Theme) => {
        setThemeState(newTheme)
        localStorage.setItem(storageKey, newTheme)
    }

    // Función para alternar tema
    const toggleTheme = () => {
        const newTheme = resolvedTheme === 'light' ? 'dark' : 'light'
        setTheme(newTheme)
    }

    return (
        <ThemeContext.Provider value={{ theme, resolvedTheme, setTheme, toggleTheme }}>
            {children}
        </ThemeContext.Provider>
    )
}

// Hook para usar el tema
export const useTheme = (): ThemeContextType => {
    const context = useContext(ThemeContext)
    if (context === undefined) {
        throw new Error('useTheme debe usarse dentro de un ThemeProvider')
    }
    return context
}

// Hook opcional que no arroja error si no hay provider
export const useThemeOptional = (): ThemeContextType | null => {
    const context = useContext(ThemeContext)
    return context ?? null
}
