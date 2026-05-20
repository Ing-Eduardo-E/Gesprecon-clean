// Componente para rutas protegidas GESPRECON
import React from 'react'
import { Navigate, useLocation } from 'react-router-dom'
import { useAuth } from '../hooks/useAuth'

interface ProtectedRouteProps {
  children: React.ReactNode
  redirectTo?: string
  requireAuth?: boolean
}

// CRÍTICO: Validar que una URL de redirección sea segura
function isValidRedirect(url: string): boolean {
  if (!url || typeof url !== 'string') {
    return false
  }

  try {
    const parsedUrl = new URL(url, window.location.origin)

    // Verificar que sea el mismo origen
    if (parsedUrl.origin !== window.location.origin) {
      return false
    }

    // Verificar que no sea una URL javascript:
    if (url.toLowerCase().startsWith('javascript:') ||
        url.toLowerCase().startsWith('data:') ||
        url.toLowerCase().startsWith('vbscript:')) {
      return false
    }

    return true
  } catch {
    // Si falla el parseo, es probablemente una URL inválida
    return false
  }
}

// CRÍTICO: Obtener una URL de redirección segura
function getSafeRedirect(defaultRedirect: string): string {
  const currentPath = window.location.pathname

  if (!isValidRedirect(currentPath)) {
    return defaultRedirect
  }

  return currentPath
}

export const ProtectedRoute: React.FC<ProtectedRouteProps> = ({
  children,
  redirectTo = '/auth/login',
  requireAuth = true
}) => {
  const { isAuthenticated, isLoading, user } = useAuth()
  const location = useLocation()

  // Ruta de cambio de contraseña obligatorio (no redirigir si ya estamos ahí)
  const CAMBIO_CONTRASENA_PATH = '/auth/cambiar-contrasena-requerida'

  // Mostrar loading mientras verifica autenticación
  if (isLoading) {
    return (
      <div className="min-h-screen flex items-center justify-center bg-gradient-to-br from-gesprecon-primary-50 to-gesprecon-secondary-50">
        <div className="text-center space-y-4">
          <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-gesprecon-primary-600 mx-auto"></div>
          <p className="text-slate-600 font-medium">Verificando sesión...</p>
        </div>
      </div>
    )
  }

  // Si requiere autenticación pero no está autenticado
  if (requireAuth && !isAuthenticated) {
    // Redirigir al login guardando la ruta actual para volver tras autenticarse
    return <Navigate to={redirectTo} state={{ from: location }} replace />
  }

  // CRÍTICO: Si el usuario tiene is_first_login=true, forzar cambio de contraseña
  // antes de que pueda acceder a cualquier otra página protegida.
  if (
    requireAuth &&
    isAuthenticated &&
    user?.is_first_login === true &&
    location.pathname !== CAMBIO_CONTRASENA_PATH
  ) {
    return <Navigate to={CAMBIO_CONTRASENA_PATH} replace />
  }

  // Si no requiere autenticación pero está autenticado (ej: página de login)
  if (!requireAuth && isAuthenticated) {
    // Si el usuario debe cambiar contraseña, ir directo al formulario
    // sin pasar por el dashboard (evita el doble redirect)
    if (user?.is_first_login === true) {
      return <Navigate to={CAMBIO_CONTRASENA_PATH} replace />
    }
    // CRÍTICO: Verificar que la URL de origen sea segura
    const fromPathname = location.state?.from?.pathname
    const safeFrom = isValidRedirect(fromPathname) ? fromPathname : '/dashboard'
    return <Navigate to={safeFrom} replace />
  }

  return <>{children}</>
}

// Componente específico para rutas públicas (login, recovery)
interface PublicRouteProps {
  children: React.ReactNode
  redirectTo?: string
}

export const PublicRoute: React.FC<PublicRouteProps> = ({
  children,
  redirectTo = '/dashboard'
}) => {
  return (
    <ProtectedRoute requireAuth={false} redirectTo={redirectTo}>
      {children}
    </ProtectedRoute>
  )
}
