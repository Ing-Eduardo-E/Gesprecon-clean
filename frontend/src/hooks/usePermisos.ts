/**
 * Hook: usePermisos
 * Sistema GESPRECON - Frontend
 * Migrado a TanStack Query
 *
 * Maneja la carga y verificación de permisos del usuario autenticado
 */

import { useCallback, useEffect } from 'react'
import { useQuery, useQueryClient } from '@tanstack/react-query'
import { permisosService } from '@/services/permisos.service'
import type {
  PermisosMap,
  ModuloSistema,
  Permiso
} from '@/types/permisos.types'

// ============================================================================
// QUERY KEYS
// ============================================================================

export const permisosQueryKeys = {
  all: ['permisos'] as const,
  misPermisos: () => [...permisosQueryKeys.all, 'mis-permisos'] as const,
}

// ============================================================================
// TYPES
// ============================================================================

interface UsePermisosReturn {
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
// HOOK PRINCIPAL
// ============================================================================

/**
 * Hook para gestionar permisos del usuario autenticado
 *
 * @example
 * ```tsx
 * function MiComponente() {
 *   const { tienePermiso, tieneAccesoModulo, loading } = usePermisos()
 *
 *   if (loading) return <div>Cargando permisos...</div>
 *
 *   return (
 *     <div>
 *       {tienePermiso('vigencias.crear_futura') && (
 *         <Button>Crear Vigencia Futura</Button>
 *       )}
 *       {tieneAccesoModulo('PRESUPUESTO') && (
 *         <Link to="/presupuesto">Ir a Presupuesto</Link>
 *       )}
 *     </div>
 *   )
 * }
 * ```
 */
export const usePermisos = (isAuthenticated?: boolean): UsePermisosReturn => {
  const queryClient = useQueryClient()

  // Determinar si debemos hacer la query
  const token = typeof window !== 'undefined'
    ? (localStorage.getItem('accessToken') || sessionStorage.getItem('accessToken'))
    : null
  const shouldFetch = isAuthenticated !== false && !!token

  const permisosQuery = useQuery({
    queryKey: permisosQueryKeys.misPermisos(),
    queryFn: () => permisosService.obtenerMisPermisos(),
    staleTime: 10 * 60 * 1000, // 10 min - permissions rarely change
    refetchOnWindowFocus: false,
    enabled: shouldFetch,
  })

  // Escuchar cambios en localStorage para detectar login/logout
  useEffect(() => {
    const handleStorageChange = (e: StorageEvent) => {
      if (e.key === 'accessToken') {
        queryClient.invalidateQueries({ queryKey: permisosQueryKeys.misPermisos() })
      }
    }

    const handleAuthChange = () => {
      queryClient.invalidateQueries({ queryKey: permisosQueryKeys.misPermisos() })
    }

    window.addEventListener('storage', handleStorageChange)
    window.addEventListener('auth-change', handleAuthChange)

    return () => {
      window.removeEventListener('storage', handleStorageChange)
      window.removeEventListener('auth-change', handleAuthChange)
    }
  }, [queryClient])

  // Derivar datos
  const responseData = permisosQuery.data
  const permisos: PermisosMap | null = shouldFetch ? (responseData?.permisos ?? null) : null
  const esSuperAdmin = shouldFetch ? (responseData?.es_superadmin ?? false) : false
  const esAdminEmpresa = shouldFetch ? (responseData?.es_admin_empresa ?? false) : false

  // Derivar loading: true inicialmente solo si deberíamos cargar
  const loading = shouldFetch ? permisosQuery.isLoading : false

  // Derivar error
  const error = permisosQuery.error
    ? (permisosQuery.error instanceof Error ? permisosQuery.error : new Error('Error desconocido al cargar permisos'))
    : null

  /**
   * Verifica si el usuario tiene un permiso específico
   */
  const tienePermiso = useCallback((codigo: string): boolean => {
    if (esSuperAdmin || esAdminEmpresa) {
      return true
    }

    if (!permisos) {
      return false
    }

    for (const modulo of Object.keys(permisos) as ModuloSistema[]) {
      const permisosModulo = permisos[modulo]
      if (permisosModulo && permisosModulo.some(p => p.codigo === codigo)) {
        return true
      }
    }

    return false
  }, [permisos, esSuperAdmin, esAdminEmpresa])

  /**
   * Verifica si el usuario tiene acceso a un módulo completo
   */
  const tieneAccesoModulo = useCallback((modulo: ModuloSistema): boolean => {
    if (esSuperAdmin || esAdminEmpresa) {
      return true
    }

    if (!permisos) {
      return false
    }

    const permisosModulo = permisos[modulo]
    return permisosModulo !== undefined && permisosModulo.length > 0
  }, [permisos, esSuperAdmin, esAdminEmpresa])

  /**
   * Obtiene todos los permisos de un módulo específico
   */
  const obtenerPermisosModulo = useCallback((modulo: ModuloSistema): Permiso[] => {
    if (!permisos) {
      return []
    }

    return permisos[modulo] || []
  }, [permisos])

  /**
   * Recarga los permisos del usuario
   */
  const recargarPermisos = useCallback(async () => {
    await queryClient.invalidateQueries({ queryKey: permisosQueryKeys.misPermisos() })
  }, [queryClient])

  return {
    permisos,
    esSuperAdmin,
    esAdminEmpresa,
    loading,
    error,
    tienePermiso,
    tieneAccesoModulo,
    obtenerPermisosModulo,
    recargarPermisos
  }
}
