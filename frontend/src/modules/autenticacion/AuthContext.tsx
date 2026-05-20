import React, { useEffect, useState, useCallback, useRef } from 'react'
import { AuthContext } from './context/AuthContext'
import { authService } from './services/authService'
import type { LoginCredentials, AuthState, AuthError, AuthContextType, ChangePasswordCredentials } from './types/auth.types'
import { logger } from '@/utils/logger'

interface AuthProviderProps {
  children: React.ReactNode
}

export const AuthProvider: React.FC<AuthProviderProps> = ({ children }) => {
  const [authState, setAuthState] = useState<AuthState>({
    isAuthenticated: false,
    user: null,
    token: null,
    isLoading: true,
    error: null
  })

  // Guard contra doble invocación (React 19 StrictMode monta/desmonta/remonta
  // los componentes en desarrollo, disparando useEffect dos veces en paralelo).
  // Sin este guard, ambas llamadas concurrentes intentan refrescar el token:
  // la primera lo rota y lo blacklistea, la segunda recibe 400 y destruye la sesión.
  const checkAuthInProgressRef = useRef(false)

  const checkAuth = useCallback(async () => {
    // Ya hay una validación en curso — salir sin hacer nada
    if (checkAuthInProgressRef.current) return
    checkAuthInProgressRef.current = true

    try {
      const user = authService.getCurrentUser()

      if (!user) {
        // Sin datos de usuario en storage — definitivamente no autenticado
        setAuthState({
          isAuthenticated: false,
          user: null,
          token: null,
          isLoading: false,
          error: null
        })
        return
      }

      // Hay datos locales del usuario — verificar con el backend si la cookie sigue activa
      // (Si la cookie expiró, validateCurrentSession devuelve null y limpia el storage)
      const validUser = await authService.validateCurrentSession()

      if (validUser) {
        setAuthState({
          isAuthenticated: true,
          user: validUser,
          token: null,  // token en HttpOnly cookie, no accesible desde JS
          isLoading: false,
          error: null
        })
      } else {
        setAuthState({
          isAuthenticated: false,
          user: null,
          token: null,
          isLoading: false,
          error: null
        })
      }
    } catch {
      setAuthState({
        isAuthenticated: false,
        user: null,
        token: null,
        isLoading: false,
        error: {
          code: 'AUTH_CHECK_ERROR',
          message: 'Error verificando autenticación'
        }
      })
    } finally {
      // Resetear el guard para permitir re-validaciones futuras
      // (ej. si el usuario navega a otra ruta y AuthProvider se remonta)
      checkAuthInProgressRef.current = false
    }
  }, [])

  useEffect(() => {
    checkAuth()
  }, [checkAuth])

  const login = useCallback(async (credentials: LoginCredentials) => {
    setAuthState(prev => ({ ...prev, isLoading: true, error: null }))

    try {
      const response = await authService.login(credentials)
      
      setAuthState({
        isAuthenticated: true,
        user: response.user,
        token: null,  // token en HttpOnly cookie
        isLoading: false,
        error: null
      })

      // Disparar evento para que otros contextos carguen sus datos
      window.dispatchEvent(new CustomEvent('auth-change'))
    } catch (error) {
      const authError: AuthError = {
        code: 'LOGIN_ERROR',
        message: error instanceof Error ? error.message : 'Error de inicio de sesión'
      }

      setAuthState(prev => ({
        ...prev,
        isLoading: false,
        error: authError
      }))

      throw authError
    }
  }, [])

  const logout = useCallback(async () => {
    setAuthState(prev => ({ ...prev, isLoading: true }))

    try {
      await authService.logout()
    } catch (error) {
      logger.warn('Error durante logout:', error)
    } finally {
      setAuthState({
        isAuthenticated: false,
        user: null,
        token: null,
        isLoading: false,
        error: null
      })

      // Disparar evento para limpiar otros datos (NO auth-logout para evitar ciclo)
      window.dispatchEvent(new CustomEvent('auth-change'))
    }
  }, [])

  const clearError = useCallback(() => {
    setAuthState(prev => ({ ...prev, error: null }))
  }, [])

  const changePassword = useCallback(async (credentials: { currentPassword: string; newPassword: string }) => {
    setAuthState(prev => ({ ...prev, isLoading: true, error: null }))

    try {
      if (!authState.isAuthenticated) {
        throw new Error('Usuario no autenticado')
      }
      
      // Construir objeto ChangePasswordCredentials completo
      const changePasswordData: ChangePasswordCredentials = {
        old_password: credentials.currentPassword,
        new_password: credentials.newPassword,
        new_password_confirm: credentials.newPassword // Backend no lo usa, pero el tipo lo requiere
      }
      
      await authService.changePassword(changePasswordData)
      
      setAuthState(prev => ({ ...prev, isLoading: false }))
    } catch (error) {
      logger.error('[AUTH_CONTEXT] Error en changePassword:', error)
      const authError: AuthError = {
        code: 'CHANGE_PASSWORD_ERROR',
        message: error instanceof Error ? error.message : 'Error cambiando contraseña'
      }

      setAuthState(prev => ({
        ...prev,
        isLoading: false,
        error: authError
      }))

      throw authError
    }
  // authState.isAuthenticated es leído dentro del callback — debe estar en las dependencias
  // authState.token siempre es null (HttpOnly cookie) — se mantiene por compatibilidad de tipo
  }, [authState.isAuthenticated, authState.token, authState.user])

  const refreshUser = useCallback(async () => {
    try {
      const user = await authService.validateCurrentSession()
      if (user) {
        setAuthState(prev => ({ ...prev, user }))
      } else {
        await logout()
      }
    } catch {
      await logout()
    }
  }, [logout])

  /**
   * Escuchar evento de sesión expirada (cuando falla refresh de token)
   */
  useEffect(() => {
    const handleSessionExpired = () => {
      // Limpiar estado SIN llamar a logout() para evitar ciclo infinito
      setAuthState({
        isAuthenticated: false,
        user: null,
        token: null,
        isLoading: false,
        error: {
          code: 'SESSION_EXPIRED',
          message: 'Su sesión ha expirado. Por favor, inicie sesión nuevamente.'
        }
      })
    }

    window.addEventListener('auth-session-expired', handleSessionExpired)

    return () => {
      window.removeEventListener('auth-session-expired', handleSessionExpired)
    }
  }, [])

  const contextValue: AuthContextType = {
    isAuthenticated: authState.isAuthenticated,
    user: authState.user,
    token: authState.token,
    isLoading: authState.isLoading,
    error: authState.error,
    login,
    logout,
    changePassword,
    clearError,
    refreshUser
  }

  return (
    <AuthContext.Provider value={contextValue}>
      {children}
    </AuthContext.Provider>
  )
}

