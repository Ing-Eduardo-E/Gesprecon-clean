import { create } from 'zustand'
import { persist } from 'zustand/middleware'
import { useShallow } from 'zustand/react/shallow'
import type { Vigencia } from '@/types'

type VigenciaActivaStore = {
  vigenciaActiva: Vigencia | null
  setVigenciaActiva: (v: Vigencia) => void
  clearVigenciaActiva: () => void
}

/**
 * Store de vigencia fiscal activa para el módulo presupuestal.
 * Persiste en sessionStorage. Al cambiar de vigencia se debe limpiar el
 * queryClient (todos los saldos y documentos son vigencia-dependientes).
 *
 * Uso:
 *   const { vigenciaActiva, setVigenciaActiva } = useVigenciaActiva()
 *   // Al cambiar: queryClient.clear()
 */
export const useVigenciaActivaStore = create<VigenciaActivaStore>()(
  persist(
    (set) => ({
      vigenciaActiva: null,
      setVigenciaActiva: (v) => set({ vigenciaActiva: v }),
      clearVigenciaActiva: () => set({ vigenciaActiva: null }),
    }),
    {
      name: 'gesprecon.presupuesto.vigencia',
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
export function useVigenciaActiva() {
  return useVigenciaActivaStore(
    useShallow((s) => ({
      vigenciaActiva: s.vigenciaActiva,
      setVigenciaActiva: s.setVigenciaActiva,
      clearVigenciaActiva: s.clearVigenciaActiva,
    })),
  )
}
