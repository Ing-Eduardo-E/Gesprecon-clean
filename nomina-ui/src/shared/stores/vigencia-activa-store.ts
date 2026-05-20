import { create } from 'zustand'
import { persist } from 'zustand/middleware'
import { useShallow } from 'zustand/react/shallow'
import type { Vigencia } from '@/types'

type VigenciaActivaStore = {
  vigenciaActiva: Vigencia | null
  setVigenciaActiva: (v: Vigencia) => void
  clearVigenciaActiva: () => void
}

export const useVigenciaActivaStore = create<VigenciaActivaStore>()(
  persist(
    (set) => ({
      vigenciaActiva: null,
      setVigenciaActiva: (v) => set({ vigenciaActiva: v }),
      clearVigenciaActiva: () => set({ vigenciaActiva: null }),
    }),
    {
      name: 'gesprecon.vigencia_activa',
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

export function useVigenciaActiva() {
  return useVigenciaActivaStore(
    useShallow((s) => ({
      vigenciaActiva: s.vigenciaActiva,
      setVigenciaActiva: s.setVigenciaActiva,
    })),
  )
}
