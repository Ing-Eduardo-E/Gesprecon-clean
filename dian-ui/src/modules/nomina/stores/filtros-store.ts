import { create } from 'zustand'
import { persist } from 'zustand/middleware'
import type { ListarEnviosParams } from '../types'

type FiltrosNomina = ListarEnviosParams & {
  setFiltros: (f: Partial<ListarEnviosParams>) => void
  resetFiltros: () => void
}

const DEFAULT: ListarEnviosParams = { page: 1, page_size: 20 }

export const useEnviosFiltrosStore = create<FiltrosNomina>()(
  persist(
    (set) => ({
      ...DEFAULT,
      setFiltros: (f) => set((prev) => ({ ...prev, ...f, page: 1 })),
      resetFiltros: () => set(DEFAULT),
    }),
    {
      name: 'gesprecon.dian.filtros_nomina',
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
