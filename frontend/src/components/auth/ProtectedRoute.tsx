/**
 * Component: ProtectedRoute
 * Sistema GESPRECON - Frontend
 * 
 * Protege rutas según permisos del usuario
 */

import React from 'react'
import { Navigate } from 'react-router-dom'
import { usePermisosContext } from '@/contexts/PermisosContext'
import type { ModuloSistema } from '@/types/permisos.types'

// ============================================================================
// TYPES
// ============================================================================

interface ProtectedRouteProps {
  /** Permiso específico requerido (opcional) */
  permiso?: string
  /** Módulo completo requerido (opcional) */
  modulo?: ModuloSistema
  /** Ruta a la que redirigir si no tiene acceso */
  redirectTo?: string
  /** Componente a mostrar si no tiene acceso (alternativa a redirect) */
  fallback?: React.ReactNode
  /** Contenido a proteger */
  children: React.ReactNode
}

// ============================================================================
// COMPONENT
// ============================================================================

/**
 * Componente para proteger rutas según permisos
 * 
 * Verifica si el usuario tiene los permisos necesarios para acceder a una ruta.
 * Si no tiene acceso, redirige o muestra un componente fallback.
 * 
 * @example
 * ```tsx
 * // Proteger por permiso específico
 * <ProtectedRoute permiso="vigencias.crear_futura">
 *   <CrearVigenciaPage />
 * </ProtectedRoute>
 * 
 * // Proteger por módulo completo
 * <ProtectedRoute modulo="PRESUPUESTO">
 *   <PresupuestoModule />
 * </ProtectedRoute>
 * 
 * // Con redirect personalizado
 * <ProtectedRoute 
 *   modulo="CONTABLE" 
 *   redirectTo="/acceso-denegado"
 * >
 *   <ContableModule />
 * </ProtectedRoute>
 * 
 * // Con fallback personalizado
 * <ProtectedRoute 
 *   permiso="vigencias.cerrar"
 *   fallback={<div>No tienes permiso para cerrar vigencias</div>}
 * >
 *   <CerrarVigenciaButton />
 * </ProtectedRoute>
 * ```
 */
export const ProtectedRoute: React.FC<ProtectedRouteProps> = ({
  permiso,
  modulo,
  redirectTo = '/sin-acceso',
  fallback,
  children
}) => {
  const { tienePermiso, tieneAccesoModulo, loading } = usePermisosContext()

  // Mostrar loading mientras se cargan los permisos
  if (loading) {
    return (
      <div className="flex items-center justify-center min-h-screen">
        <div className="text-center">
          <div className="inline-block animate-spin rounded-full h-12 w-12 border-b-2 border-gesprecon-primary-600"></div>
          <p className="mt-4 text-sm text-gray-600">Verificando permisos...</p>
        </div>
      </div>
    )
  }

  // Verificar permiso específico
  if (permiso && !tienePermiso(permiso)) {
    if (fallback) {
      return <>{fallback}</>
    }
    return <Navigate to={redirectTo} replace />
  }

  // Verificar acceso a módulo
  if (modulo && !tieneAccesoModulo(modulo)) {
    if (fallback) {
      return <>{fallback}</>
    }
    return <Navigate to={redirectTo} replace />
  }

  // Usuario tiene acceso, renderizar children
  return <>{children}</>
}

/**
 * HOC para proteger componentes con permisos
 * 
 * @example
 * ```tsx
 * const ProtectedCrearVigencia = withPermission(
 *   CrearVigenciaPage,
 *   { permiso: 'vigencias.crear_futura' }
 * )
 * ```
 */
export const withPermission = <P extends object>(
  Component: React.ComponentType<P>,
  protection: Omit<ProtectedRouteProps, 'children'>
) => {
  return (props: P) => (
    <ProtectedRoute {...protection}>
      <Component {...props} />
    </ProtectedRoute>
  )
}
