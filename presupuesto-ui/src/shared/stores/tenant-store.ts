import { create } from 'zustand'
import { persist } from 'zustand/middleware'
import { useShallow } from 'zustand/react/shallow'
import type { Tenant } from '@/types'

type TenantStore = {
  tenant: Tenant | null
  setTenant: (t: Tenant) => void
  clearTenant: () => void
}

/**
 * Store del tenant activo.
 * Persiste en sessionStorage para sobrevivir refresh sin salir de la pestaña.
 * Nunca usar localStorage (riesgo de mezclar tenants entre pestañas).
 */
export const useTenantStore = create<TenantStore>()(
  persist(
    (set) => ({
      tenant: null,
      setTenant: (t) => set({ tenant: t }),
      clearTenant: () => set({ tenant: null }),
    }),
    {
      name: 'gesprecon.tenant',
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

/** Hook tipado con shallow equality para evitar re-renders innecesarios */
export function useTenant() {
  return useTenantStore(
    useShallow((s) => ({ tenant: s.tenant, setTenant: s.setTenant })),
  )
}
