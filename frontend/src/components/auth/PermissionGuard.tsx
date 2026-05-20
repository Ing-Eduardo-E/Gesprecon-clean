/**
 * Component: PermissionGuard
 * Sistema GESPRECON - Frontend
 * 
 * Muestra u oculta elementos según permisos del usuario
 */

import React from 'react'
import { usePermisosContext } from '@/contexts/PermisosContext'
import type { ModuloSistema } from '@/types/permisos.types'

// ============================================================================
// TYPES
// ============================================================================

interface PermissionGuardProps {
  /** Permiso específico requerido (opcional) */
  permiso?: string
  /** Módulo completo requerido (opcional) */
  modulo?: ModuloSistema
  /** Componente a mostrar si no tiene acceso */
  fallback?: React.ReactNode
  /** Contenido a proteger */
  children: React.ReactNode
}

// ============================================================================
// COMPONENT
// ============================================================================

/**
 * Componente para mostrar/ocultar elementos según permisos
 * 
 * A diferencia de ProtectedRoute, este componente NO redirige.
 * Simplemente muestra u oculta el contenido.
 * 
 * @example
 * ```tsx
 * // Mostrar botón solo si tiene permiso
 * <PermissionGuard permiso="vigencias.crear_futura">
 *   <Button>Crear Vigencia Futura</Button>
 * </PermissionGuard>
 * 
 * // Mostrar sección solo si tiene acceso al módulo
 * <PermissionGuard modulo="PRESUPUESTO">
 *   <PresupuestoCard />
 * </PermissionGuard>
 * 
 * // Con fallback personalizado
 * <PermissionGuard 
 *   permiso="vigencias.cerrar"
 *   fallback={<Badge>Sin permiso</Badge>}
 * >
 *   <CerrarVigenciaButton />
 * </PermissionGuard>
 * ```
 */
export const PermissionGuard: React.FC<PermissionGuardProps> = ({
  permiso,
  modulo,
  fallback = null,
  children
}) => {
  const { tienePermiso, tieneAccesoModulo, loading } = usePermisosContext()

  // Mientras carga, no mostrar nada (o podríamos mostrar un skeleton)
  if (loading) {
    return null
  }

  // Verificar permiso específico
  if (permiso && !tienePermiso(permiso)) {
    return <>{fallback}</>
  }

  // Verificar acceso a módulo
  if (modulo && !tieneAccesoModulo(modulo)) {
    return <>{fallback}</>
  }

  // Usuario tiene acceso, renderizar children
  return <>{children}</>
}

/**
 * Componente para renderizar condicionalmente según múltiples permisos
 * Útil cuando se necesita verificar varios permisos a la vez
 * 
 * @example
 * ```tsx
 * <MultiPermissionGuard 
 *   permisos={['vigencias.ver_todas', 'vigencias.crear_futura']}
 *   requireAll={true} // Requiere TODOS los permisos (AND)
 * >
 *   <AdminPanel />
 * </MultiPermissionGuard>
 * 
 * <MultiPermissionGuard 
 *   permisos={['presupuesto.ver', 'contable.ver']}
 *   requireAll={false} // Requiere AL MENOS UNO (OR)
 * >
 *   <FinanzasSection />
 * </MultiPermissionGuard>
 * ```
 */
interface MultiPermissionGuardProps {
  permisos: string[]
  requireAll?: boolean // true = AND, false = OR
  fallback?: React.ReactNode
  children: React.ReactNode
}

export const MultiPermissionGuard: React.FC<MultiPermissionGuardProps> = ({
  permisos,
  requireAll = true,
  fallback = null,
  children
}) => {
  const { tienePermiso, loading } = usePermisosContext()

  if (loading) {
    return null
  }

  const tieneAcceso = requireAll
    ? permisos.every(p => tienePermiso(p))  // Todos los permisos (AND)
    : permisos.some(p => tienePermiso(p))   // Al menos uno (OR)

  if (!tieneAcceso) {
    return <>{fallback}</>
  }

  return <>{children}</>
}
