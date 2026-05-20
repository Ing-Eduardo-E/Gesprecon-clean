import { useAuthStore } from '@/shared/stores/auth-store'
import type { PermisoKey } from '@/types'

/**
 * Verifica si el usuario autenticado tiene el permiso indicado.
 *
 * @example
 * const puedeCrear = usePermiso('comercial.clientes.crear')
 */
export function usePermiso(permiso: PermisoKey): boolean {
  return useAuthStore((s) => s.hasPermiso(permiso))
}

/** Verifica si el usuario tiene TODOS los permisos del array */
export function useTodosPermisos(permisos: PermisoKey[]): boolean {
  return useAuthStore((s) => permisos.every((p) => s.hasPermiso(p)))
}

/** Verifica si el usuario tiene AL MENOS UNO de los permisos del array */
export function useAlgunPermiso(permisos: PermisoKey[]): boolean {
  return useAuthStore((s) => permisos.some((p) => s.hasPermiso(p)))
}
