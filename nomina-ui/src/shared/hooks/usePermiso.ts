import { useAuthStore } from '@/shared/stores/auth-store'
import type { PermisoKey } from '@/types'

/**
 * Devuelve `true` si el usuario autenticado tiene el permiso indicado.
 * Sin re-renders innecesarios: usa `useAuthStore.getState()` en la verificación.
 */
export function usePermiso(permiso: PermisoKey): boolean {
  return useAuthStore((s) => s.user?.permisos.includes(permiso) ?? false)
}

/**
 * Devuelve `true` si el usuario tiene al menos uno de los permisos indicados.
 */
export function useAlgunPermiso(permisos: PermisoKey[]): boolean {
  return useAuthStore((s) => permisos.some((p) => s.user?.permisos.includes(p) ?? false))
}

/**
 * Devuelve `true` si el usuario tiene todos los permisos indicados.
 */
export function useTodosPermisos(permisos: PermisoKey[]): boolean {
  return useAuthStore((s) => permisos.every((p) => s.user?.permisos.includes(p) ?? false))
}
