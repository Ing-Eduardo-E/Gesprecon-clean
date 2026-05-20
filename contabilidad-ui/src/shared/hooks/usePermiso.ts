import { useAuthStore } from '@/shared/stores/auth-store'
import type { PermisoKey } from '@/types'

/**
 * Verifica si el usuario actual tiene el permiso dado.
 */
export function usePermiso(permiso: PermisoKey): boolean {
  const user = useAuthStore((s) => s.user)
  if (!user) return false
  return user.permisos.includes(permiso)
}

/**
 * Verifica si el usuario tiene alguno de los permisos dados.
 */
export function useAlgunPermiso(permisos: PermisoKey[]): boolean {
  const user = useAuthStore((s) => s.user)
  if (!user) return false
  return permisos.some((p) => user.permisos.includes(p))
}
