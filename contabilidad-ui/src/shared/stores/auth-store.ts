import { create } from 'zustand'
import { persist } from 'zustand/middleware'
import { useShallow } from 'zustand/react/shallow'
import type { AuthUser } from '@/types'

type AuthStore = {
  user: AuthUser | null
  setUser: (u: AuthUser) => void
  clearUser: () => void
}

export const useAuthStore = create<AuthStore>()(
  persist(
    (set) => ({
      user: null,
      setUser: (u) => set({ user: u }),
      clearUser: () => set({ user: null }),
    }),
    {
      name: 'gesprecon.auth',
      storage: {
        getItem: (key) => {
          const raw = sessionStorage.getItem(key)
          return raw ? (JSON.parse(raw) as ReturnType<typeof JSON.parse>) : null
        },
        setItem: (key, value) => sessionStorage.setItem(key, JSON.stringify(value)),
        removeItem: (key) => sessionStorage.removeItem(key),
      },
    },
  ),
)

export function useAuthUser() {
  return useAuthStore(useShallow((s) => ({ user: s.user, setUser: s.setUser })))
}
