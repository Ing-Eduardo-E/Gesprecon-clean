/**
 * Context: Permisos
 * Sistema GESPRECON - Frontend
 * 
 * Provee permisos del usuario a toda la aplicación
 */

import React, { createContext, useContext } from 'react'
import { usePermisos } from '@/hooks/usePermisos'
import { useAuth } from '@/modules/autenticacion/hooks/useAuth'
import type { 
  PermisosMap, 
  ModuloSistema,
  Permiso
} from '@/types/permisos.types'

// ============================================================================
// TYPES
// ============================================================================

interface PermisosContextValue {
  /** Permisos agrupados por módulo */
  permisos: PermisosMap | null
  /** Indica si el usuario es SuperAdmin (nivel sistema) */
  esSuperAdmin: boolean
  /** Indica si el usuario es Administrador de Empresa (acceso total a su empresa) */
  esAdminEmpresa: boolean
  /** Indica si está cargando los permisos */
  loading: boolean
  /** Error si ocurrió durante la carga */
  error: Error | null
  /** Verifica si el usuario tiene un permiso específico */
  tienePermiso: (codigo: string) => boolean
  /** Verifica si el usuario tiene acceso a un módulo completo */
  tieneAccesoModulo: (modulo: ModuloSistema) => boolean
  /** Obtiene todos los permisos de un módulo específico */
  obtenerPermisosModulo: (modulo: ModuloSistema) => Permiso[]
  /** Recarga los permisos del usuario */
  recargarPermisos: () => Promise<void>
}

// ============================================================================
// CONTEXT
// ============================================================================

const PermisosContext = createContext<PermisosContextValue | undefined>(undefined)

// ============================================================================
// PROVIDER
// ============================================================================

interface PermisosProviderProps {
  children: React.ReactNode
}

/**
 * Provider de Permisos
 * 
 * Provee los permisos del usuario autenticado a toda la aplicación
 * 
 * @example
 * ```tsx
 * function App() {
 *   return (
 *     <AuthProvider>
 *       <PermisosProvider>
 *         <Router>
 *           <Routes />
 *         </Router>
 *       </PermisosProvider>
 *     </AuthProvider>
 *   )
 * }
 * ```
 */
export const PermisosProvider: React.FC<PermisosProviderProps> = ({ children }) => {
  const { isAuthenticated } = useAuth()
  const permisosData = usePermisos(isAuthenticated)

  return (
    <PermisosContext.Provider value={permisosData}>
      {children}
    </PermisosContext.Provider>
  )
}

// ============================================================================
// HOOK
// ============================================================================

/**
 * Hook para acceder al contexto de permisos
 * 
 * @throws Error si se usa fuera del PermisosProvider
 * 
 * @example
 * ```tsx
 * function MiComponente() {
 *   const { tienePermiso, loading } = usePermisosContext()
 * 
 *   if (loading) return <div>Cargando...</div>
 * 
 *   return (
 *     <div>
 *       {tienePermiso('vigencias.crear_futura') && (
 *         <Button>Crear Vigencia</Button>
 *       )}
 *     </div>
 *   )
 * }
 * ```
 */
// eslint-disable-next-line react-refresh/only-export-components
export const usePermisosContext = (): PermisosContextValue => {
  const context = useContext(PermisosContext)
  
  if (context === undefined) {
    throw new Error('usePermisosContext debe ser usado dentro de un PermisosProvider')
  }
  
  return context
}
