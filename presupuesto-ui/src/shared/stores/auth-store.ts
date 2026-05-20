import { create } from 'zustand'
import { persist } from 'zustand/middleware'
import { useShallow } from 'zustand/react/shallow'
import type { AuthUser, PermisoKey, Vigencia } from '@/types'

type AuthStore = {
  user: AuthUser | null
  vigencia: Vigencia | null
  setUser: (u: AuthUser) => void
  setVigencia: (v: Vigencia) => void
  clearAuth: () => void
  hasPermiso: (p: PermisoKey) => boolean
}

/**
 * Store de autenticación.
 * Tokens viven en cookies HttpOnly — aquí solo guardamos la info del usuario.
 */
export const useAuthStore = create<AuthStore>()(
  persist(
    (set, get) => ({
      user: null,
      vigencia: null,
      setUser: (u) => set({ user: u }),
      setVigencia: (v) => set({ vigencia: v }),
      clearAuth: () => set({ user: null, vigencia: null }),
      hasPermiso: (p) => get().user?.permisos.includes(p) ?? false,
    }),
    {
      name: 'gesprecon.auth',
      storage: {
        getItem: (key) => {
          const raw = sessionStorage.getItem(key)
          return raw ? JSON.parse(raw) : null
        },
        setItem: (key, value) => sessionStorage.setItem(key, JSON.stringify(value)),
        removeItem: (key) => sessionStorage.removeItem(key),
      },
    },
  ),
)

/** Hook conveniente con shallow equality */
export function useAuth() {
  return useAuthStore(
    useShallow((s) => ({ user: s.user, vigencia: s.vigencia, hasPermiso: s.hasPermiso })),
  )
}
