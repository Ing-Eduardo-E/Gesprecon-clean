import React from 'react'
import { Navigate } from 'react-router-dom'
import { useAuth } from '@/modules/autenticacion/hooks/useAuth'

// Tipos de roles de usuario
export type UserRole = 'admin' | 'user' | 'superadmin' | 'viewer' | string

interface RoleProtectedRouteProps {
  children: React.ReactNode
  requiredRole?: UserRole | UserRole[]
  redirectTo?: string
  modulo?: string
}

/**
 * Componente para proteger rutas basándose en el rol del usuario
 * @param requiredRole - Rol o roles requeridos para acceder a la ruta
 * @param redirectTo - Ruta a la que redirigir si no tiene permiso (default: /dashboard)
 */
export const RoleProtectedRoute: React.FC<RoleProtectedRouteProps> = ({
  children,
  requiredRole,
  redirectTo = '/dashboard',
  modulo
}) => {
  const { user, isAuthenticated } = useAuth()

  // Si no está autenticado, redirigir al login
  if (!isAuthenticated || !user) {
    return <Navigate to="/auth/login" replace />
  }

  // Si no se especifica rol requerido, permitir acceso
  if (!requiredRole) {
    return <>{children}</>
  }

  const userRole = user.rol?.codigo as UserRole

  // Verificar si el rol del usuario coincide con alguno de los roles requeridos
  const hasRequiredRole = Array.isArray(requiredRole)
    ? requiredRole.includes(userRole)
    : userRole === requiredRole

  // Si no tiene el rol requerido, redirigir
  if (!hasRequiredRole) {
    return <Navigate to={redirectTo} replace />
  }

  return <>{children}</>
}
